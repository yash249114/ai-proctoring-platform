import "../../lib/monaco";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Editor from "@monaco-editor/react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Play, FlaskConical, RotateCcw, Minus, Plus, CheckCircle2, XCircle, Clock, TerminalSquare, ListChecks, Keyboard, EyeOff,
  ChevronDown, AlertTriangle, Cpu, GripHorizontal, Copy, Check,
} from "lucide-react";
import api from "../../api/axios";
import { useTheme } from "../../context/ThemeContext";
import Spinner from "../ui/Spinner";
import { cn, errMsg } from "../../lib/cn";

export const LANGUAGES = [
  { id: "python", label: "Python 3", monaco: "python", file: "main.py" },
  { id: "javascript", label: "JavaScript", monaco: "javascript", file: "main.js" },
  { id: "java", label: "Java 17", monaco: "java", file: "Main.java" },
  { id: "cpp", label: "C++17", monaco: "cpp", file: "main.cpp" },
  { id: "c", label: "C17", monaco: "c", file: "main.c" },
];

export const TEMPLATES = {
  python: `import sys\n\ndef main():\n    data = sys.stdin.read().split()\n    # write your solution here\n\nif __name__ == "__main__":\n    main()\n`,
  javascript: `const input = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/);\n\nfunction main() {\n  // write your solution here\n}\n\nmain();\n`,
  java: `import java.util.*;\nimport java.io.*;\n\npublic class Main {\n    public static void main(String[] args) throws IOException {\n        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\n        // write your solution here\n    }\n}\n`,
  cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    // write your solution here\n    return 0;\n}\n`,
  c: `#include <stdio.h>\n#include <stdlib.h>\n\nint main(void) {\n    // write your solution here\n    return 0;\n}\n`,
};

const VERDICT = {
  accepted: { label: "Accepted", cls: "text-emerald-400", bg: "bg-emerald-500/10 border-emerald-500/25", icon: CheckCircle2 },
  wrong_answer: { label: "Wrong Answer", cls: "text-red-400", bg: "bg-red-500/10 border-red-500/25", icon: XCircle },
  time_limit_exceeded: { label: "Time Limit Exceeded", cls: "text-amber-400", bg: "bg-amber-500/10 border-amber-500/25", icon: Clock },
  memory_limit_exceeded: { label: "Memory Limit Exceeded", cls: "text-amber-400", bg: "bg-amber-500/10 border-amber-500/25", icon: Cpu },
  output_limit_exceeded: { label: "Output Limit Exceeded", cls: "text-amber-400", bg: "bg-amber-500/10 border-amber-500/25", icon: AlertTriangle },
  runtime_error: { label: "Runtime Error", cls: "text-orange-400", bg: "bg-orange-500/10 border-orange-500/25", icon: AlertTriangle },
  compilation_error: { label: "Compilation Error", cls: "text-pink-400", bg: "bg-pink-500/10 border-pink-500/25", icon: XCircle },
  success: { label: "Finished", cls: "text-emerald-400", bg: "bg-emerald-500/10 border-emerald-500/25", icon: CheckCircle2 },
};

function defineThemes(monaco) {
  monaco.editor.defineTheme("albus-dark", {
    base: "vs-dark",
    inherit: true,
    rules: [
      { token: "comment", foreground: "6b6b80", fontStyle: "italic" },
      { token: "keyword", foreground: "b4a5ff" },
      { token: "string", foreground: "8bd5ca" },
      { token: "number", foreground: "f5a97f" },
      { token: "type", foreground: "7dc4e4" },
      { token: "function", foreground: "8aadf4" },
    ],
    colors: {
      "editor.background": "#0b0b10",
      "editor.foreground": "#e4e4ec",
      "editor.lineHighlightBackground": "#ffffff07",
      "editor.lineHighlightBorder": "#00000000",
      "editor.selectionBackground": "#7c6cff40",
      "editor.inactiveSelectionBackground": "#7c6cff20",
      "editorCursor.foreground": "#9b8cff",
      "editorLineNumber.foreground": "#3c3c4a",
      "editorLineNumber.activeForeground": "#9b8cff",
      "editorIndentGuide.background1": "#ffffff0a",
      "editorIndentGuide.activeBackground1": "#ffffff1f",
      "editorBracketMatch.background": "#7c6cff22",
      "editorBracketMatch.border": "#7c6cff66",
      "editorWidget.background": "#14141b",
      "editorWidget.border": "#ffffff14",
      "editorSuggestWidget.background": "#14141b",
      "editorSuggestWidget.selectedBackground": "#7c6cff30",
      "scrollbarSlider.background": "#ffffff12",
      "scrollbarSlider.hoverBackground": "#ffffff20",
      "scrollbar.shadow": "#00000000",
    },
  });
  monaco.editor.defineTheme("albus-light", {
    base: "vs",
    inherit: true,
    rules: [
      { token: "comment", foreground: "8c8ca0", fontStyle: "italic" },
      { token: "keyword", foreground: "6352f0" },
      { token: "string", foreground: "0f7b6c" },
      { token: "number", foreground: "c2410c" },
    ],
    colors: {
      "editor.background": "#ffffff",
      "editor.lineHighlightBackground": "#6352f008",
      "editor.lineHighlightBorder": "#00000000",
      "editorLineNumber.foreground": "#c4c4d0",
      "editorLineNumber.activeForeground": "#6352f0",
      "editorCursor.foreground": "#6352f0",
      "editor.selectionBackground": "#6352f030",
      "scrollbar.shadow": "#00000000",
    },
  });
}

function Pre({ label, children, tone }) {
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">{label}</span>
        <button
          onClick={() => { navigator.clipboard?.writeText(children || ""); setCopied(true); setTimeout(() => setCopied(false), 1200); }}
          className="rounded p-0.5 text-foreground-subtle transition-colors hover:text-foreground"
          aria-label={`Copy ${label}`}
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
        </button>
      </div>
      <pre className={cn("max-h-40 overflow-auto rounded-lg border border-border bg-surface-sunken/70 px-3 py-2 font-mono text-[12px] leading-relaxed", tone || "text-foreground/90")}>
        {children === "" ? <span className="italic text-foreground-subtle">(empty)</span> : children}
      </pre>
    </div>
  );
}

export default function CodeEditorIDE({
  questionId,
  sessionId,
  testCases = [],
  hiddenCount = 0,
  value,
  language = "python",
  onChange,
  onLanguageChange,
  readOnly = false,
  storageKey,
}) {
  const { theme } = useTheme();
  const [fontSize, setFontSize] = useState(14);
  const [panel, setPanel] = useState("tests");
  const [panelHeight, setPanelHeight] = useState(260);
  const [collapsed, setCollapsed] = useState(false);
  const [running, setRunning] = useState(null); // "tests" | "custom" | null
  const [result, setResult] = useState(null);
  const [custom, setCustom] = useState({ stdin: testCases[0]?.input || "", out: null });
  const [activeCase, setActiveCase] = useState(0);
  const [cursor, setCursor] = useState({ line: 1, col: 1 });
  const [langOpen, setLangOpen] = useState(false);
  const editorRef = useRef(null);
  const runRef = useRef(() => {});

  const lang = LANGUAGES.find((l) => l.id === language) || LANGUAGES[0];
  const code = value ?? TEMPLATES[lang.id];

  useEffect(() => {
    setResult(null);
    setActiveCase(0);
    setCustom({ stdin: testCases[0]?.input || "", out: null });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [questionId]);

  const draftKey = (l) => (storageKey ? `${storageKey}:${l}` : null);

  const switchLanguage = (next) => {
    setLangOpen(false);
    if (next === lang.id) return;
    try {
      if (draftKey(lang.id)) localStorage.setItem(draftKey(lang.id), code);
    } catch { /* storage may be unavailable */ }
    let restored = null;
    try { restored = draftKey(next) ? localStorage.getItem(draftKey(next)) : null; } catch { /* ignore */ }
    onLanguageChange?.(next);
    onChange?.(restored || TEMPLATES[next]);
  };

  const runTests = useCallback(async () => {
    if (running || readOnly) return;
    setRunning("tests");
    setPanel("tests");
    setCollapsed(false);
    try {
      const { data } = await api.post("/execute/run", { language: lang.id, code, question_id: questionId, session_id: sessionId });
      setResult(data);
      const firstFail = data.cases?.findIndex((c) => !c.passed);
      setActiveCase(firstFail > -1 ? firstFail : 0);
    } catch (e) {
      setResult({ status: "error", error: errMsg(e, "Execution failed") });
    } finally {
      setRunning(null);
    }
  }, [running, readOnly, lang.id, code, questionId, sessionId]);

  const runCustom = useCallback(async () => {
    if (running || readOnly) return;
    setRunning("custom");
    setPanel("custom");
    setCollapsed(false);
    try {
      const { data } = await api.post("/execute", { language: lang.id, code, stdin: custom.stdin });
      setCustom((c) => ({ ...c, out: data }));
    } catch (e) {
      setCustom((c) => ({ ...c, out: { status: "error", stderr: errMsg(e, "Execution failed") } }));
    } finally {
      setRunning(null);
    }
  }, [running, readOnly, lang.id, code, custom.stdin]);

  runRef.current = testCases.length ? runTests : runCustom;

  const onMount = (editor, monaco) => {
    editorRef.current = editor;
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => runRef.current());
    editor.onDidChangeCursorPosition((e) => setCursor({ line: e.position.lineNumber, col: e.position.column }));
    editor.focus();
  };

  const startDrag = (e) => {
    e.preventDefault();
    const startY = e.clientY;
    const startH = panelHeight;
    const move = (ev) => setPanelHeight(Math.min(window.innerHeight * 0.7, Math.max(120, startH + (startY - ev.clientY))));
    const up = () => { window.removeEventListener("mousemove", move); window.removeEventListener("mouseup", up); document.body.style.cursor = ""; };
    document.body.style.cursor = "row-resize";
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
  };

  const options = useMemo(() => ({
    fontSize,
    fontFamily: "'Geist Mono', 'JetBrains Mono', 'SF Mono', monospace",
    fontLigatures: true,
    minimap: { enabled: false },
    scrollBeyondLastLine: false,
    padding: { top: 16, bottom: 16 },
    lineNumbersMinChars: 3,
    tabSize: 4,
    automaticLayout: true,
    bracketPairColorization: { enabled: true },
    guides: { bracketPairs: true, indentation: true },
    smoothScrolling: true,
    cursorBlinking: "smooth",
    cursorSmoothCaretAnimation: "on",
    renderLineHighlight: "all",
    overviewRulerBorder: false,
    hideCursorInOverviewRuler: true,
    scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10 },
    readOnly,
  }), [fontSize, readOnly]);

  const v = result?.status && VERDICT[result.status];
  const cases = result?.cases || [];
  const shown = cases[activeCase];

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden bg-surface-raised">
      {/* Toolbar */}
      <div className="flex h-11 flex-shrink-0 items-center gap-2 border-b border-border px-2.5">
        <div className="relative">
          <button
            onClick={() => setLangOpen((o) => !o)}
            className="flex h-7 items-center gap-1.5 rounded-lg border border-border bg-surface-overlay/60 px-2.5 text-xs font-medium text-foreground transition-colors hover:border-border-strong"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-accent" />
            {lang.label}
            <ChevronDown size={13} className={cn("text-foreground-subtle transition-transform", langOpen && "rotate-180")} />
          </button>
          <AnimatePresence>
            {langOpen && (
              <motion.div
                initial={{ opacity: 0, y: -4, scale: 0.97 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -4, scale: 0.97 }}
                transition={{ duration: 0.12 }}
                className="absolute left-0 top-9 z-30 w-44 overflow-hidden rounded-xl border border-border-strong bg-surface-raised p-1 shadow-elevated-lg"
                onMouseLeave={() => setLangOpen(false)}
              >
                {LANGUAGES.map((l) => (
                  <button key={l.id} onClick={() => switchLanguage(l.id)}
                    className={cn("flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-foreground/5", l.id === lang.id ? "text-foreground" : "text-foreground-muted")}>
                    {l.label}
                    {l.id === lang.id && <Check size={12} className="text-accent" />}
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
        <span className="hidden font-mono text-[11px] text-foreground-subtle sm:inline">{lang.file}</span>

        <div className="ml-auto flex items-center gap-1">
          <div className="hidden items-center rounded-lg border border-border md:flex">
            <button onClick={() => setFontSize((f) => Math.max(11, f - 1))} className="p-1.5 text-foreground-subtle hover:text-foreground" aria-label="Smaller font"><Minus size={12} /></button>
            <span className="w-6 text-center font-mono text-[11px] text-foreground-muted">{fontSize}</span>
            <button onClick={() => setFontSize((f) => Math.min(24, f + 1))} className="p-1.5 text-foreground-subtle hover:text-foreground" aria-label="Larger font"><Plus size={12} /></button>
          </div>
          <button
            onClick={() => onChange?.(TEMPLATES[lang.id])}
            className="rounded-lg p-1.5 text-foreground-subtle transition-colors hover:bg-foreground/5 hover:text-foreground"
            title="Reset to template"
            aria-label="Reset code"
          >
            <RotateCcw size={14} />
          </button>
          <button
            onClick={runCustom}
            disabled={!!running || readOnly}
            className="flex h-7 items-center gap-1.5 rounded-lg border border-border bg-surface-overlay/60 px-2.5 text-xs font-medium text-foreground transition-all hover:border-border-strong disabled:opacity-50"
          >
            {running === "custom" ? <Spinner size={12} /> : <Play size={12} />} Run
          </button>
          <button
            onClick={runTests}
            disabled={!!running || readOnly || !testCases.length}
            title="Ctrl/⌘ + Enter"
            className="group flex h-7 items-center gap-1.5 rounded-lg bg-emerald-500/90 px-3 text-xs font-medium text-white shadow-[0_0_0_1px_rgb(16_185_129/0.6),0_6px_16px_-6px_rgb(16_185_129/0.7)] transition-all hover:bg-emerald-500 disabled:opacity-50"
          >
            {running === "tests" ? <Spinner size={12} /> : <FlaskConical size={12} />} Run tests
          </button>
        </div>
      </div>

      {/* Editor */}
      <div className="relative min-h-0 flex-1">
        <Editor
          height="100%"
          language={lang.monaco}
          value={code}
          theme={theme === "light" ? "albus-light" : "albus-dark"}
          beforeMount={defineThemes}
          onMount={onMount}
          onChange={(val) => onChange?.(val ?? "")}
          options={options}
          loading={<div className="flex h-full items-center justify-center gap-2 text-xs text-foreground-muted"><Spinner size={14} /> Loading editor…</div>}
        />
        {running && <div className="absolute inset-x-0 top-0 h-0.5 overflow-hidden"><div className="h-full w-full origin-left animate-progress-indeterminate bg-accent" /></div>}
      </div>

      {/* Console */}
      <div className="flex flex-shrink-0 flex-col border-t border-border bg-surface" style={{ height: collapsed ? 40 : panelHeight }}>
        {!collapsed && (
          <div onMouseDown={startDrag} className="group flex h-2 cursor-row-resize items-center justify-center" aria-hidden="true">
            <GripHorizontal size={14} className="text-foreground-subtle/40 transition-colors group-hover:text-foreground-muted" />
          </div>
        )}
        <div className={cn("flex items-center gap-1 px-2.5", collapsed ? "h-10" : "h-8")}>
          {[
            { id: "tests", label: "Test cases", icon: ListChecks, badge: result?.total ? `${result.passed}/${result.total}` : testCases.length || null },
            { id: "custom", label: "Custom input", icon: Keyboard },
          ].map((t) => (
            <button key={t.id} onClick={() => { setPanel(t.id); setCollapsed(false); }}
              className={cn("relative flex h-7 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium transition-colors", panel === t.id && !collapsed ? "bg-foreground/[0.07] text-foreground" : "text-foreground-muted hover:text-foreground")}>
              <t.icon size={13} /> {t.label}
              {t.badge != null && <span className="rounded bg-foreground/[0.06] px-1 font-mono text-[10px] text-foreground-muted">{t.badge}</span>}
            </button>
          ))}
          {v && panel === "tests" && !collapsed && (
            <span className={cn("ml-2 hidden items-center gap-1.5 text-xs font-medium sm:flex", v.cls)}>
              <v.icon size={13} /> {v.label}
            </span>
          )}
          <button onClick={() => setCollapsed((c) => !c)} className="ml-auto rounded-md p-1 text-foreground-subtle hover:text-foreground" aria-label={collapsed ? "Expand console" : "Collapse console"}>
            <ChevronDown size={15} className={cn("transition-transform", collapsed && "rotate-180")} />
          </button>
        </div>

        {!collapsed && (
          <div className="min-h-0 flex-1 overflow-auto px-3 pb-3 pt-1">
            {panel === "tests" ? (
              running === "tests" ? (
                <div className="space-y-2 pt-2">
                  {(testCases.length ? testCases : [0]).map((_, i) => (
                    <div key={i} className="flex items-center gap-3 rounded-lg border border-border px-3 py-2.5 text-xs text-foreground-muted" style={{ animation: `fadeIn .3s ${i * 80}ms both` }}>
                      <Spinner size={13} className="text-accent" /> Running case {i + 1}…
                    </div>
                  ))}
                </div>
              ) : result?.error ? (
                <div className="mt-2 rounded-lg border border-red-500/25 bg-red-500/[0.06] p-3 text-xs text-red-400">{result.error}</div>
              ) : result?.status === "compilation_error" ? (
                <div className="space-y-2 pt-2">
                  <div className={cn("inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium", VERDICT.compilation_error.bg, VERDICT.compilation_error.cls)}>
                    <XCircle size={13} /> Compilation error
                  </div>
                  <Pre label="Compiler output" tone="text-pink-300">{result.compile_output}</Pre>
                </div>
              ) : result ? (
                <div className="grid gap-3 pt-2 md:grid-cols-[200px_1fr]">
                  <div className="flex gap-1.5 overflow-x-auto md:flex-col md:overflow-visible">
                    {cases.map((c, i) => (
                      <button key={i} onClick={() => setActiveCase(i)}
                        className={cn("flex flex-shrink-0 items-center gap-2 rounded-lg border px-2.5 py-1.5 text-left text-xs transition-all", i === activeCase ? "border-border-strong bg-foreground/[0.05]" : "border-transparent hover:bg-foreground/[0.03]")}
                        style={{ animation: `slideUp .4s cubic-bezier(.16,1,.3,1) ${i * 60}ms both` }}>
                        {c.passed ? <CheckCircle2 size={13} className="text-emerald-400" /> : <XCircle size={13} className="text-red-400" />}
                        <span className="text-foreground">Case {i + 1}</span>
                        <span className="ml-auto font-mono text-[10px] text-foreground-subtle">{c.time_ms}ms</span>
                      </button>
                    ))}
                    {hiddenCount > 0 && (
                      <div className="flex flex-shrink-0 items-center gap-2 px-2.5 py-1.5 text-[11px] text-foreground-subtle">
                        <EyeOff size={12} /> +{hiddenCount} hidden on submit
                      </div>
                    )}
                  </div>
                  {shown && (
                    <div className="min-w-0 space-y-2.5">
                      <div className={cn("text-xs font-medium", (VERDICT[shown.status] || VERDICT.wrong_answer).cls)}>{(VERDICT[shown.status] || VERDICT.wrong_answer).label}</div>
                      <Pre label="Input">{shown.input}</Pre>
                      <div className="grid gap-2.5 sm:grid-cols-2">
                        <Pre label="Expected">{shown.expected}</Pre>
                        <Pre label="Your output" tone={shown.passed ? "text-emerald-300" : "text-red-300"}>{shown.actual}</Pre>
                      </div>
                      {shown.stderr && <Pre label="stderr" tone="text-orange-300">{shown.stderr}</Pre>}
                    </div>
                  )}
                </div>
              ) : testCases.length ? (
                <div className="grid gap-3 pt-2 md:grid-cols-[200px_1fr]">
                  <div className="flex gap-1.5 md:flex-col">
                    {testCases.map((_, i) => (
                      <button key={i} onClick={() => setActiveCase(i)}
                        className={cn("flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs", i === activeCase ? "border-border-strong bg-foreground/[0.05] text-foreground" : "border-transparent text-foreground-muted hover:bg-foreground/[0.03]")}>
                        <span className="h-3 w-3 rounded-full border border-border-strong" /> Case {i + 1}
                      </button>
                    ))}
                    {hiddenCount > 0 && <div className="flex items-center gap-2 px-2.5 py-1.5 text-[11px] text-foreground-subtle"><EyeOff size={12} /> +{hiddenCount} hidden</div>}
                  </div>
                  <div className="space-y-2.5">
                    <Pre label="Input">{testCases[activeCase]?.input}</Pre>
                    <Pre label="Expected output">{testCases[activeCase]?.expected_output}</Pre>
                    <p className="flex items-center gap-1.5 text-[11px] text-foreground-subtle"><kbd className="kbd">Ctrl</kbd>+<kbd className="kbd">Enter</kbd> to run tests</p>
                  </div>
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-foreground-subtle">
                  No sample test cases for this question. Use Custom input to try your code.
                </div>
              )
            ) : (
              <div className="grid h-full gap-3 pt-2 md:grid-cols-2">
                <div className="flex min-h-[100px] flex-col">
                  <span className="mb-1.5 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">stdin</span>
                  <textarea
                    value={custom.stdin}
                    onChange={(e) => setCustom((c) => ({ ...c, stdin: e.target.value }))}
                    spellCheck={false}
                    placeholder="Type program input…"
                    className="input-field flex-1 resize-none font-mono text-[12px]"
                  />
                </div>
                <div className="flex min-h-[100px] flex-col">
                  <span className="mb-1.5 flex items-center gap-2 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">
                    <TerminalSquare size={12} /> Output
                    {custom.out?.time_ms != null && <span className="ml-auto font-mono normal-case tracking-normal">{custom.out.time_ms}ms · exit {custom.out.exit_code}</span>}
                  </span>
                  <pre className="flex-1 overflow-auto rounded-xl border border-border bg-surface-sunken/70 px-3 py-2 font-mono text-[12px] leading-relaxed">
                    {running === "custom" ? (
                      <span className="flex items-center gap-2 text-foreground-muted"><Spinner size={12} /> Executing…</span>
                    ) : custom.out ? (
                      <>
                        {custom.out.status && custom.out.status !== "success" && VERDICT[custom.out.status] && (
                          <span className={cn("mb-1 block font-sans text-xs font-medium", VERDICT[custom.out.status].cls)}>{VERDICT[custom.out.status].label}</span>
                        )}
                        <span className="text-foreground/90">{custom.out.stdout}</span>
                        {custom.out.stderr && <span className="block text-orange-300">{custom.out.stderr}</span>}
                        {!custom.out.stdout && !custom.out.stderr && <span className="italic text-foreground-subtle">(no output)</span>}
                      </>
                    ) : (
                      <span className="text-foreground-subtle">Click Run to execute with this input.</span>
                    )}
                  </pre>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Status bar */}
      <div className="flex h-6 flex-shrink-0 items-center gap-3 border-t border-border bg-surface-raised px-3 font-mono text-[10.5px] text-foreground-subtle">
        <span>{lang.label}</span>
        <span>UTF-8</span>
        {result?.total > 0 && (
          <span className={cn(result.passed === result.total ? "text-emerald-400" : "text-foreground-muted")}>
            {result.passed}/{result.total} passed
          </span>
        )}
        <span className="ml-auto">Ln {cursor.line}, Col {cursor.col}</span>
      </div>
    </div>
  );
}
