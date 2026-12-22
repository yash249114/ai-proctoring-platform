"""Which sandbox the judge picks when Docker is asked for but missing."""

import os

import pytest

from app.config import settings
from app.core.exceptions import ServiceUnavailableError
from app.services import judge


@pytest.fixture
def no_docker(monkeypatch):
    monkeypatch.setattr(settings, "EXECUTION_BACKEND", "docker")
    monkeypatch.setattr(settings, "EXECUTION_DOCKER_CMD", "no-such-docker-binary")
    monkeypatch.setattr(judge, "_docker_seen", None)


async def test_missing_docker_is_detected(no_docker):
    assert await judge.docker_ready() is False


@pytest.mark.skipif(os.name == "nt", reason="the rlimit sandbox only exists on Linux and macOS")
async def test_falls_back_to_local_sandbox_without_docker(no_docker):
    result = await judge.run_code("python", "print(input()[::-1])", "abc")
    assert (result["status"], result["stdout"].strip()) == ("success", "cba")


@pytest.mark.skipif(os.name != "nt", reason="Windows only")
async def test_windows_refuses_to_run_code_unprotected(no_docker):
    with pytest.raises(ServiceUnavailableError):
        await judge.run_code("python", "print(1)")
