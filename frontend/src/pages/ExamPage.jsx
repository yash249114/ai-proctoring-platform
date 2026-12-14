import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ChevronLeft, ChevronRight, CheckCircle2, GripVertical, Code2, ListChecks } from "lucide-react";
import useWebSocket from "../hooks/useWebSocket";
import useTimer from "../hooks/useTimer";
import useFullscreen from "../hooks/useFullscreen";
import useProctoring from "../hooks/useProctoring";
import useWebcam from "../hooks/useWebcam";
import ExamToolbar from "../components/exam/ExamToolbar";
import { MCQOptions, ProblemStatement } from "../components/exam/QuestionPanel";
import SubmissionModal from "../components/exam/SubmissionModal";
import ProctorOverlay from "../components/exam/ProctorOverlay";
import ProctorCam from "../components/exam/ProctorCam";
import CodeEditorIDE, { TEMPLATES } from "../components/editor/CodeEditorIDE";
import ErrorBoundary from "../components/ui/ErrorBoundary";
import Button from "../components/ui/Button";
import { FullScreenLoader } from "../components/auth/ProtectedRoute";
import { showToast } from "../components/ui/Toast";
import api from "../api/axios";
import { cn, errMsg } from "../lib/cn";

function Timed({ session, onExpire, children }) {
  const { timeLeft } = useTimer(session.duration_minutes || 60, onExpire, session.remaining_seconds);
  return children(timeLeft);
}

export default function ExamPage() {
  const { sessionId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [session, setSession] = useState(location.state?.session_id === sessionId ? location.state : null);
  const [loadError, setLoadError] = useState(null);
  const [current, setCurrent] = useState(0);
  const [answers, setAnswers] = useState({});
  const [languages, setLanguages] = useState({});
  const [showConfirm, setShowConfirm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [disqualified, setDisqualified] = useState(null);
  const [split, setSplit] = useState(42);
  const [mobileTab, setMobileTab] = useState("problem");
  const submittedRef = useRef(false);
  const answersRef = useRef({});
  const languagesRef = useRef({});
  const wsSendTimer = useRef(null);
  answersRef.current = answers;
  languagesRef.current = languages;

  const { sendMessage, lastMessage, connectionStatus, latency } = useWebSocket(sessionId);
  const { isFullscreen, requestFullscreen } = useFullscreen(sendMessage);
  const { violationCount, setViolationCount } = useProctoring(sendMessage, null);
  const cam = useWebcam({
    onFaceAway: (secs) => sendMessage("proctor_event", { event: "face_away", severity: secs > 10 ? "high" : "medium", duration_seconds: secs }),
    onDenied: () => sendMessage("proctor_event", { event: "camera_denied", severity: "medium" }),
  });

  // Load or resume session
  useEffect(() => {
    if (session) return;
    api.get(`/exam/session/${sessionId}`).then(({ data }) => setSession(data)).catch((e) => setLoadError(errMsg(e, "Failed to load exam session")));
  }, [session, sessionId]);

  // Seed answers from server (resume) or local drafts
  useEffect(() => {
    if (!session) return;
    const a = { ...(session.answers || {}) };
    const l = { ...(session.languages || {}) };
    session.questions.forEach((q) => {
      if (q.type !== "coding") return;
      l[q.id] = l[q.id] || "python";
      if (!a[q.id]) a[q.id] = TEMPLATES[l[q.id]];
    });
    setAnswers(a);
    setLanguages(l);
  }, [session]);

  // Webcam snapshots every 30s
  useEffect(() => {
    const id = setInterval(() => {
      const img = cam.getScreenshot();
      if (img) sendMessage("webcam_snapshot", { image: img });
    }, 30000);
    return () => clearInterval(id);
  }, [cam.getScreenshot, sendMessage]);

  const submit = useCallback(async (auto = false) => {
    if (submittedRef.current) return;
    submittedRef.current = true;
    setSubmitting(true);
    try {
      await api.post("/exam/submit", { session_id: sessionId, answers: answersRef.current, languages: languagesRef.current });
      if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {});
      navigate(`/results/${sessionId}`, { replace: true });
    } catch (e) {
      const msg = errMsg(e, "Submission failed");
      if (/already/i.test(msg)) return navigate(`/results/${sessionId}`, { replace: true });
      submittedRef.current = false;
      setSubmitting(false);
      showToast(auto ? `Auto-submit failed: ${msg}. Retrying…` : msg, "error");
      if (auto) setTimeout(() => submit(true), 3000);
    }
  }, [sessionId, navigate]);

  // WS messages
  useEffect(() => {
    if (!lastMessage) return;
    if (lastMessage.type === "warning") {
      showToast(lastMessage.message, "warning", 6000);
      if (typeof lastMessage.violation_count === "number") setViolationCount(lastMessage.violation_count);
    }
    if (lastMessage.type === "disqualified") {
      setDisqualified(lastMessage.reason || "Disqualified");
      setTimeout(() => submit(true), 1200);
    }
  }, [lastMessage, submit, setViolationCount]);

  const questions = useMemo(() => session?.questions || [], [session]);
  const q = questions[current];

  const isAnswered = useCallback(
    (qq) => {
      const v = answers[qq.id];
      if (!v || !v.trim()) return false;
      if (qq.type === "coding") return v.trim() !== (TEMPLATES[languages[qq.id] || "python"] || "").trim();
      return true;
    },
    [answers, languages]
  );
  const answered = questions.filter(isAnswered).length;

  const updateAnswer = useCallback((qid, val, isCode) => {
    setAnswers((p) => ({ ...p, [qid]: val }));
    clearTimeout(wsSendTimer.current);
    wsSendTimer.current = setTimeout(() => {
      sendMessage("answer_update", { question_id: qid, answer: val });
      if (isCode) sendMessage("code_change", { question_id: qid, code: val, language: languagesRef.current[qid] });
    }, isCode ? 800 : 0);
  }, [sendMessage]);

  // Keyboard: 1-9 choose MCQ option, Alt+←/→ navigate
  useEffect(() => {
    const h = (e) => {
      if (e.altKey && e.key === "ArrowRight") setCurrent((c) => Math.min(questions.length - 1, c + 1));
      if (e.altKey && e.key === "ArrowLeft") setCurrent((c) => Math.max(0, c - 1));
      if (q && q.type !== "coding" && /^[1-9]$/.test(e.key) && !e.target.closest?.("input,textarea,.monaco-editor")) {
        const opt = q.options?.[Number(e.key) - 1];
        if (opt) updateAnswer(q.id, opt, false);
      }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [q, questions.length, updateAnswer]);

  // Warn before leaving
  useEffect(() => {
    const h = (e) => { if (!submittedRef.current) { e.preventDefault(); e.returnValue = ""; } };
    window.addEventListener("beforeunload", h);
    return () => window.removeEventListener("beforeunload", h);
  }, []);

  const startSplit = (e) => {
    e.preventDefault();
    const move = (ev) => setSplit(Math.min(65, Math.max(25, (ev.clientX / window.innerWidth) * 100)));
    const up = () => { window.removeEventListener("mousemove", move); window.removeEventListener("mouseup", up); document.body.style.cursor = ""; };
    document.body.style.cursor = "col-resize";
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
  };

  const onExpire = () => {
    showToast("Time's up — submitting your answers", "info");
    submit(true);
  };

  if (loadError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface px-4">
        <div className="card w-full max-w-md p-10 text-center animate-scale-in">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-red-500/10 text-red-400"><AlertTriangle size={22} /></div>
          <h2 className="text-lg font-semibold text-foreground">Can&apos;t open this exam</h2>
          <p className="mt-2 text-sm text-foreground-muted">{loadError}</p>
          <Button className="mt-6" onClick={() => navigate("/student/dashboard")}>Back to dashboard</Button>
        </div>
      </div>
    );
  }
  if (!session) return <FullScreenLoader label="Loading exam" />;

  const isCoding = q?.type === "coding";

  return (
    <ErrorBoundary>
          <div className="exam-mode flex h-screen flex-col bg-surface">
            <Timed session={session} onExpire={onExpire}>
              {(timeLeft) => (
            <ExamToolbar
              title={session.assessment_title}
              timeLeft={timeLeft}
              total={(session.duration_minutes || 60) * 60}
              connectionStatus={connectionStatus}
              latency={latency}
              violationCount={violationCount}
              answered={answered}
              count={questions.length}
              onSubmit={() => setShowConfirm(true)}
              isFullscreen={isFullscreen}
              onFullscreen={requestFullscreen}
            />
              )}
            </Timed>

            <div className="flex min-h-0 flex-1">
              {/* Question rail */}
              <nav className="hidden w-14 flex-shrink-0 flex-col items-center gap-1.5 overflow-y-auto border-r border-border bg-surface-raised/40 py-3 sm:flex" aria-label="Questions">
                {questions.map((qq, i) => {
                  const done = isAnswered(qq);
                  const active = i === current;
                  return (
                    <button
                      key={qq.id}
                      onClick={() => setCurrent(i)}
                      title={qq.title}
                      className={cn(
                        "relative flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg font-mono text-xs font-medium transition-all duration-200",
                        active ? "bg-accent text-white shadow-glow" : done ? "bg-emerald-500/10 text-emerald-400 hover:bg-emerald-500/20" : "text-foreground-muted hover:bg-foreground/[0.06] hover:text-foreground"
                      )}
                    >
                      {i + 1}
                      {done && !active && <CheckCircle2 size={10} className="absolute -right-0.5 -top-0.5 rounded-full bg-surface text-emerald-400" />}
                    </button>
                  );
                })}
              </nav>

              {q && isCoding ? (
                <>
                  {/* Mobile tab switch */}
                  <div className="flex min-h-0 flex-1 flex-col lg:hidden">
                    <div className="flex border-b border-border">
                      {[["problem", "Problem", ListChecks], ["code", "Code", Code2]].map(([id, label, Icon]) => (
                        <button key={id} onClick={() => setMobileTab(id)} className={cn("flex flex-1 items-center justify-center gap-1.5 py-2.5 text-xs font-medium", mobileTab === id ? "border-b-2 border-accent text-foreground" : "text-foreground-muted")}>
                          <Icon size={13} /> {label}
                        </button>
                      ))}
                    </div>
                    {mobileTab === "problem" ? (
                      <div className="flex-1 overflow-y-auto p-5"><ProblemStatement q={q} index={current} /></div>
                    ) : (
                      <div className="min-h-0 flex-1">
                        <CodeEditorIDE key={q.id} questionId={q.id} sessionId={sessionId} testCases={q.test_cases} hiddenCount={q.hidden_test_count}
                          value={answers[q.id]} language={languages[q.id]} storageKey={`albus:${sessionId}:${q.id}`}
                          onChange={(v) => updateAnswer(q.id, v, true)} onLanguageChange={(l) => setLanguages((p) => ({ ...p, [q.id]: l }))} />
                      </div>
                    )}
                  </div>
                  {/* Desktop split */}
                  <div className="hidden min-h-0 flex-1 lg:flex">
                    <div className="overflow-y-auto px-7 py-6" style={{ width: `${split}%` }}>
                      <ProblemStatement q={q} index={current} />
                    </div>
                    <div onMouseDown={startSplit} className="group relative w-1.5 flex-shrink-0 cursor-col-resize bg-border/0 transition-colors hover:bg-accent/40" aria-hidden="true">
                      <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-border" />
                      <GripVertical size={12} className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 text-foreground-subtle opacity-0 transition-opacity group-hover:opacity-100" />
                    </div>
                    <div className="min-h-0 min-w-0 flex-1">
                      <CodeEditorIDE key={q.id} questionId={q.id} sessionId={sessionId} testCases={q.test_cases} hiddenCount={q.hidden_test_count}
                        value={answers[q.id]} language={languages[q.id]} storageKey={`albus:${sessionId}:${q.id}`}
                        onChange={(v) => updateAnswer(q.id, v, true)} onLanguageChange={(l) => setLanguages((p) => ({ ...p, [q.id]: l }))} />
                    </div>
                  </div>
                </>
              ) : q ? (
                <div className="flex-1 overflow-y-auto">
                  <div className="mx-auto max-w-3xl px-6 py-10">
                    <ProblemStatement q={q} index={current} />
                    <div className="mt-8"><MCQOptions q={q} answer={answers[q.id]} onAnswer={(v) => updateAnswer(q.id, v, false)} /></div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-1 items-center justify-center text-sm text-foreground-muted">This assessment has no questions.</div>
              )}
            </div>

            <footer className="flex h-12 flex-shrink-0 items-center justify-between border-t border-border bg-surface-raised/60 px-3 backdrop-blur sm:px-4">
              <Button size="sm" variant="ghost" icon={ChevronLeft} disabled={current === 0} onClick={() => setCurrent((c) => c - 1)}>Previous</Button>
              <div className="flex items-center gap-1 sm:hidden">
                <span className="font-mono text-xs text-foreground-muted">{current + 1} / {questions.length}</span>
              </div>
              <div className="hidden items-center gap-3 text-[11px] text-foreground-subtle sm:flex">
                <kbd className="kbd">Alt</kbd>+<kbd className="kbd">←</kbd><kbd className="kbd">→</kbd> navigate
              </div>
              {current < questions.length - 1 ? (
                <Button size="sm" variant="secondary" iconRight={ChevronRight} onClick={() => setCurrent((c) => c + 1)}>Next</Button>
              ) : (
                <Button size="sm" onClick={() => setShowConfirm(true)}>Finish</Button>
              )}
            </footer>

            <AnimatePresence>
              {!isFullscreen && !disqualified && (
                <motion.div initial={{ y: 40, opacity: 0, x: "-50%" }} animate={{ y: 0, opacity: 1, x: "-50%" }} exit={{ y: 40, opacity: 0, x: "-50%" }}
                  className="fixed bottom-16 left-1/2 z-40 flex items-center gap-3 rounded-xl border border-amber-500/30 bg-surface-raised/95 px-4 py-2 text-xs text-amber-400 shadow-elevated-lg backdrop-blur">
                  <AlertTriangle size={14} /> You&apos;re not in full screen.
                  <button onClick={requestFullscreen} className="rounded-md bg-amber-500/15 px-2 py-0.5 font-medium hover:bg-amber-500/25">Enter full screen</button>
                </motion.div>
              )}
            </AnimatePresence>

            <SubmissionModal show={showConfirm} questions={questions} isAnswered={isAnswered} onCancel={() => setShowConfirm(false)}
              onSubmit={() => submit(false)} submitting={submitting} onJump={(i) => { setCurrent(i); setShowConfirm(false); }} />
            <ProctorOverlay show={!!disqualified} reason={disqualified} />
            <ProctorCam attach={cam.attach} status={cam.status} error={cam.error} facePresent={cam.facePresent} onRetry={cam.retry} />
          </div>
    </ErrorBoundary>
  );
}
