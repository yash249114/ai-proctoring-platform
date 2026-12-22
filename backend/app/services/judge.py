"""Code judge — compiles and runs submissions against test cases.

Two sandbox backends:
  * ``local``  — subprocess with rlimits, stripped env, isolated temp dir, hard timeout.
  * ``docker`` — the same commands inside a throwaway, network-less container.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.config import settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

ACCEPTED = "accepted"
WRONG_ANSWER = "wrong_answer"
RUNTIME_ERROR = "runtime_error"
TIME_LIMIT = "time_limit_exceeded"
COMPILE_ERROR = "compilation_error"
MEMORY_LIMIT = "memory_limit_exceeded"
OUTPUT_LIMIT = "output_limit_exceeded"

LANGUAGES: dict[str, dict] = {
    "python": {
        "file": "main.py",
        "run": [sys.executable if settings.EXECUTION_BACKEND == "local" else "python3", "-I", "-B", "main.py"],
        "image": "python:3.12-slim",
        "limit_as": True,
    },
    "javascript": {
        "file": "main.js",
        "run": ["node", "--max-old-space-size={mem}", "main.js"],
        "image": "node:20-slim",
        "limit_as": False,
    },
    "c": {
        "file": "main.c",
        "compile": ["gcc", "-O2", "-std=c17", "-o", "main", "main.c", "-lm"],
        "run": ["./main"],
        "image": "gcc:13",
        "limit_as": True,
    },
    "cpp": {
        "file": "main.cpp",
        "compile": ["g++", "-O2", "-std=c++17", "-o", "main", "main.cpp"],
        "run": ["./main"],
        "image": "gcc:13",
        "limit_as": True,
    },
    "java": {
        "file": "{cls}.java",
        "compile": ["javac", "-encoding", "UTF-8", "{cls}.java"],
        "run": ["java", "-Xmx{mem}m", "-Xss64m", "-XX:+UseSerialGC", "-cp", ".", "{cls}"],
        "image": "eclipse-temurin:17-jdk",
        "limit_as": False,
    },
}

ALIASES = {"py": "python", "python3": "python", "js": "javascript", "node": "javascript", "c++": "cpp"}

_JAVA_CLASS = re.compile(r"public\s+(?:final\s+)?class\s+([A-Za-z_]\w*)")


def normalize_language(lang: str) -> str:
    lang = (lang or "").strip().lower()
    return ALIASES.get(lang, lang)


@dataclass
class RunResult:
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    time_ms: int = 0
    timed_out: bool = False
    output_exceeded: bool = False


@dataclass
class CaseResult:
    index: int
    status: str
    passed: bool
    time_ms: int
    input: str | None = None
    expected: str | None = None
    actual: str | None = None
    stderr: str | None = None
    hidden: bool = False

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


@dataclass
class JudgeResult:
    status: str
    passed: int = 0
    total: int = 0
    compile_output: str = ""
    cases: list[CaseResult] = field(default_factory=list)
    time_ms: int = 0

    @property
    def score(self) -> float:
        return round(100.0 * self.passed / self.total, 2) if self.total else 0.0

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "passed": self.passed,
            "total": self.total,
            "score": self.score,
            "compile_output": self.compile_output,
            "time_ms": self.time_ms,
            "cases": [c.to_dict() for c in self.cases],
        }


def normalize_output(text: str) -> str:
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines = [ln.rstrip() for ln in lines]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def outputs_match(actual: str, expected: str) -> bool:
    a, e = normalize_output(actual), normalize_output(expected)
    if a == e:
        return True
    if a.split() == e.split():
        return True
    try:  # "[0, 1]" and "[0,1]" are the same answer
        return json.loads(a) == json.loads(e)
    except ValueError:
        return False


def _truncate(text: str, limit: int = 4000) -> str:
    return text if len(text) <= limit else text[:limit] + "\n… (truncated)"


def _preexec(limit_as: bool):
    mem = settings.EXECUTION_MAX_MEMORY_MB * 1024 * 1024
    cpu = settings.EXECUTION_TIMEOUT_SECONDS + 1
    out = settings.EXECUTION_MAX_OUTPUT_SIZE * 4

    def _apply():  # pragma: no cover - runs in child
        import resource

        os.setsid()
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        resource.setrlimit(resource.RLIMIT_FSIZE, (out, out))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if limit_as:
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))

    return _apply


def _sandbox_env() -> dict:
    return {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": "/tmp",
        "LANG": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }


# Caps how many sandboxes run at once, across all users.
_slots = asyncio.Semaphore(4)
_docker_seen: tuple[bool, float] | None = None  # (engine answered, when we asked)


async def docker_ready() -> bool:
    """Whether the Docker engine answers. A yes is kept; a no is asked again after 30 seconds."""
    global _docker_seen
    if _docker_seen and (_docker_seen[0] or time.monotonic() - _docker_seen[1] < 30):
        return _docker_seen[0]
    try:
        proc = await asyncio.create_subprocess_exec(
            *settings.EXECUTION_DOCKER_CMD.split(), "info", "--format", "{{.ServerVersion}}",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        ok = await asyncio.wait_for(proc.wait(), 20) == 0
    except (OSError, asyncio.TimeoutError):
        ok = False
    if not ok:
        logger.warning("EXECUTION_BACKEND=docker but Docker isn't answering")
    _docker_seen = (ok, time.monotonic())
    return ok


def _docker_cmd(cmd: list[str], workdir: Path, limit_as: bool, image: str, timeout: float) -> list[str]:
    """Wrap a command in a throwaway container: no network, no capabilities, read-only root, capped memory."""
    docker = settings.EXECUTION_DOCKER_CMD.split()
    mount = str(workdir)
    if docker[0].startswith("wsl"):
        mount = f"/mnt/{workdir.drive[0].lower()}{workdir.as_posix()[2:]}"
    # Java and Node cap their own heap, and need headroom above it for the runtime itself.
    memory = settings.EXECUTION_MAX_MEMORY_MB + (0 if limit_as else 256)
    return [
        *docker, "run", "--rm", "-i", "--pull", "never", "--network", "none",
        f"--memory={memory}m", f"--memory-swap={memory}m", "--pids-limit=128", "--cpus=1",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
        "--read-only", "--tmpfs=/tmp:size=64m", "-v", f"{mount}:/w", "-w", "/w", image,
        # Killing the docker client leaves the container running, so the limit is enforced inside it.
        "timeout", "-s", "KILL", str(timeout), *cmd,
    ]


async def _exec(cmd: list[str], workdir: Path, stdin: str, timeout: float, limit_as: bool, image: str) -> RunResult:
    async with _slots:
        return await _exec_one(cmd, workdir, stdin, timeout, limit_as, image)


async def _exec_one(cmd: list[str], workdir: Path, stdin: str, timeout: float, limit_as: bool, image: str) -> RunResult:
    # Docker when it's asked for and answering. Otherwise the rlimit sandbox, which exists
    # only on Linux and macOS (Render has no Docker); Windows has no safe fallback.
    docker = settings.EXECUTION_BACKEND == "docker" and await docker_ready()
    limit_ms = timeout * 1000
    if docker:
        cmd = _docker_cmd(cmd, workdir, limit_as, image, timeout)
        preexec = None
        env = None
        timeout += 15  # container start-up
    elif os.name == "nt":
        # There are no rlimits on Windows, so candidate code would run unprotected.
        raise ServiceUnavailableError("The code runner needs Docker on Windows, and Docker isn't answering. Try again in a minute.")
    else:
        preexec = _preexec(limit_as)
        env = _sandbox_env()

    start = time.perf_counter()
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(workdir),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            preexec_fn=preexec,
        )
    except FileNotFoundError as e:
        if not docker:
            raise
        raise ServiceUnavailableError("The code runner is offline. Try again in a minute.") from e
    timed_out = False
    try:
        out, err = await asyncio.wait_for(proc.communicate(stdin.encode()), timeout=timeout)
    except asyncio.TimeoutError:
        timed_out = True
        try:
            os.killpg(proc.pid, 9) if preexec else proc.kill()
        except ProcessLookupError:
            pass
        out, err = await proc.communicate()
    elapsed = int((time.perf_counter() - start) * 1000)

    limit = settings.EXECUTION_MAX_OUTPUT_SIZE
    exceeded = len(out) > limit
    stdout = out[:limit].decode("utf-8", errors="replace")
    stderr = err[:limit].decode("utf-8", errors="replace")
    code = proc.returncode if proc.returncode is not None else -9
    if docker and code == 125:  # docker itself failed, not the submission
        logger.error("Sandbox failed to start: %s", stderr[:500])
        raise ServiceUnavailableError("The code runner is offline. Try again in a minute.")
    if docker and code == 137:  # killed: by the time limit, else by the memory limit
        if elapsed >= limit_ms:
            timed_out = True
        else:
            stderr += "\nout of memory"
    # RLIMIT_CPU kills with SIGXCPU (-24) / SIGKILL (-9)
    if code in (-24, 152) or (code == -9 and not timed_out and elapsed >= timeout * 900):
        timed_out = True
    return RunResult(stdout, stderr, code, elapsed, timed_out, exceeded)


class Workspace:
    def __init__(self, language: str, code: str):
        self.language = normalize_language(language)
        if self.language not in LANGUAGES:
            raise ValueError(f"Unsupported language: {language}. Supported: {', '.join(LANGUAGES)}")
        self.cfg = LANGUAGES[self.language]
        self.code = code
        self.dir = Path(tempfile.mkdtemp(prefix="albus_judge_"))
        os.chmod(self.dir, 0o777)
        cls = "Main"
        if self.language == "java":
            m = _JAVA_CLASS.search(code)
            cls = m.group(1) if m else "Main"
        self.subs = {"cls": cls, "mem": str(settings.EXECUTION_MAX_MEMORY_MB)}
        (self.dir / self._fmt(self.cfg["file"])).write_text(code, encoding="utf-8")

    def _fmt(self, s: str) -> str:
        return s.format(**self.subs)

    def _cmd(self, key: str) -> list[str]:
        return [self._fmt(c) for c in self.cfg[key]]

    async def compile(self) -> tuple[bool, str]:
        if "compile" not in self.cfg:
            if self.language == "python":
                r = await _exec([self._cmd("run")[0], "-m", "py_compile", "main.py"], self.dir, "", 15, False, self.cfg["image"])
                if r.exit_code != 0:
                    return False, _truncate(r.stderr.replace(str(self.dir) + "/", ""))
            return True, ""
        r = await _exec(self._cmd("compile"), self.dir, "", 30, False, self.cfg["image"])
        if r.timed_out:
            return False, "Compilation timed out"
        if r.exit_code != 0:
            return False, _truncate((r.stderr or r.stdout).replace(str(self.dir) + "/", ""))
        return True, ""

    async def run(self, stdin: str) -> RunResult:
        return await _exec(
            self._cmd("run"), self.dir, stdin, settings.EXECUTION_TIMEOUT_SECONDS,
            self.cfg["limit_as"], self.cfg["image"],
        )

    def cleanup(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)


def _classify(r: RunResult) -> str:
    if r.timed_out:
        return TIME_LIMIT
    if r.output_exceeded:
        return OUTPUT_LIMIT
    if r.exit_code != 0:
        low = r.stderr.lower()
        if "memoryerror" in low or "out of memory" in low or "bad_alloc" in low or "outofmemoryerror" in low:
            return MEMORY_LIMIT
        return RUNTIME_ERROR
    return ""


async def run_code(language: str, code: str, stdin: str = "") -> dict:
    """Compile and run once with custom stdin."""
    ws = Workspace(language, code)
    try:
        ok, compile_out = await ws.compile()
        if not ok:
            return {"status": COMPILE_ERROR, "stdout": "", "stderr": compile_out, "exit_code": 1,
                    "time_ms": 0, "timed_out": False, "compile_output": compile_out}
        r = await ws.run(stdin)
        status = _classify(r) or "success"
        return {"status": status, "stdout": _truncate(r.stdout, 20000), "stderr": _truncate(r.stderr),
                "exit_code": r.exit_code, "time_ms": r.time_ms, "timed_out": r.timed_out, "compile_output": ""}
    finally:
        ws.cleanup()


async def judge(language: str, code: str, test_cases: list[dict], reveal_hidden: bool = False) -> JudgeResult:
    """Compile once, then run every test case. Hidden cases never leak I/O unless ``reveal_hidden``."""
    if not code or not code.strip():
        return JudgeResult(status=COMPILE_ERROR, total=len(test_cases), compile_output="No code submitted")
    ws = Workspace(language, code)
    try:
        ok, compile_out = await ws.compile()
        if not ok:
            return JudgeResult(status=COMPILE_ERROR, total=len(test_cases), compile_output=compile_out)

        sem = asyncio.Semaphore(4)

        async def one(i: int, tc: dict) -> CaseResult:
            async with sem:
                r = await ws.run(tc.get("input", "") or "")
            status = _classify(r)
            expected = tc.get("expected_output", tc.get("output", "")) or ""
            if not status:
                status = ACCEPTED if outputs_match(r.stdout, expected) else WRONG_ANSWER
            hidden = bool(tc.get("hidden")) and not reveal_hidden
            return CaseResult(
                index=i, status=status, passed=status == ACCEPTED, time_ms=r.time_ms,
                input=None if hidden else tc.get("input", ""),
                expected=None if hidden else expected,
                actual=None if hidden else _truncate(r.stdout),
                stderr=None if hidden else (_truncate(r.stderr) or None),
                hidden=bool(tc.get("hidden")),
            )

        cases = await asyncio.gather(*(one(i, tc) for i, tc in enumerate(test_cases)))
        passed = sum(c.passed for c in cases)
        first_fail = next((c.status for c in cases if not c.passed), None)
        return JudgeResult(
            status=ACCEPTED if first_fail is None else first_fail,
            passed=passed, total=len(cases), cases=list(cases),
            time_ms=max((c.time_ms for c in cases), default=0),
        )
    finally:
        ws.cleanup()
