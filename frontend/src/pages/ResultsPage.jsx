import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, CheckCircle2, XCircle, Clock, ShieldAlert, ShieldCheck, Trophy, Code2, ListChecks, Lightbulb, Cpu, EyeOff } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Badge from "../components/ui/Badge";
import { ScoreRing, ProgressBar } from "../components/ui/Progress";
import { Skeleton } from "../components/ui/Skeleton";
import Spinner from "../components/ui/Spinner";
import api from "../api/axios";
import { cn, errMsg, scoreTone } from "../lib/cn";

const VERDICT_LABEL = {
  correct: ["Accepted", "passed"], partially_correct: ["Partial", "warning"], wrong: ["Wrong", "failed"], wrong_answer: ["Wrong answer", "failed"],
  compilation_error: ["Compile error", "failed"], runtime_error: ["Runtime error", "failed"], time_limit_exceeded: ["Time limit", "warning"],
  not_attempted: ["Not attempted", "draft"], not_evaluated: ["Not evaluated", "draft"], ai_graded: ["AI graded", "info"], evaluation_error: ["Error", "failed"],
  no_correct_answer_set: ["No key", "draft"], memory_limit_exceeded: ["Memory limit", "warning"], unsupported_language: ["Unsupported", "failed"],
};

function Evaluating() {
  return (
    <div className="flex flex-col items-center py-20 text-center">
      <div className="relative mb-6">
        <div className="absolute inset-0 animate-ping rounded-full bg-accent/20" style={{ animationDuration: "1.8s" }} />
        <div className="relative flex h-16 w-16 items-center justify-center rounded-full border border-border-strong bg-surface-raised"><Spinner size={26} className="text-accent" /></div>
      </div>
      <h2 className="text-lg font-semibold text-foreground">Judging your submission</h2>
      <p className="mt-1.5 max-w-sm text-sm text-foreground-muted">Your code is being compiled and run against every test case, including hidden ones. This usually takes a few seconds.</p>
    </div>
  );
}

export default function ResultsPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const tries = useRef(0);

  useEffect(() => {
    let timer;
    let alive = true;
    const load = async () => {
      try {
        const { data: d } = await api.get(`/exam/results/${sessionId}`);
        if (!alive) return;
        setData(d);
        if (!d.evaluated && tries.current++ < 60) timer = setTimeout(load, 2000);
      } catch (e) {
        if (alive) setError(errMsg(e, "Couldn't load results"));
      }
    };
    load();
    return () => { alive = false; clearTimeout(timer); };
  }, [sessionId]);

  const ps = data?.proctoring_summary || {};
  const coding = data?.questions?.filter((q) => q.type === "coding") || [];
  const tests = coding.reduce((a, q) => [a[0] + (q.passed || 0), a[1] + (q.total || 0)], [0, 0]);

  return (
    <DashboardLayout title="Results">
      <button onClick={() => navigate("/student/dashboard")} className="group mb-6 inline-flex items-center gap-1.5 text-[13px] text-foreground-muted transition-colors hover:text-foreground">
        <ArrowLeft size={14} className="transition-transform group-hover:-translate-x-0.5" /> My assessments
      </button>

      {error ? (
        <Card className="text-sm text-red-400">{error}</Card>
      ) : !data ? (
        <div className="space-y-4"><Skeleton height="h-48" variant="card" /><Skeleton height="h-64" variant="card" /></div>
      ) : !data.evaluated ? (
        <Card><Evaluating /></Card>
      ) : (
        <>
          <Card className="relative overflow-hidden p-8 animate-slide-up">
            <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-accent/20 blur-[90px]" />
            <div className="relative flex flex-col items-center gap-8 md:flex-row">
              <ScoreRing value={data.total_score} size={148} stroke={10} tone={scoreTone(data.total_score) === "muted" ? "accent" : scoreTone(data.total_score)} sublabel="overall" />
              <div className="flex-1 text-center md:text-left">
                <div className="flex flex-wrap items-center justify-center gap-2 md:justify-start">
                  {data.disqualified ? <Badge variant="disqualified" dot>Disqualified</Badge> : <Badge variant="passed" dot>Submitted</Badge>}
                </div>
                <h1 className="mt-3 text-2xl font-semibold tracking-tight text-foreground">{data.assessment_title}</h1>
                {data.disqualified && <p className="mt-1 text-sm text-red-400">{data.disqualify_reason}</p>}
                <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {[
                    { icon: Trophy, label: "Score", value: `${Math.round(data.total_score)}%` },
                    { icon: Code2, label: "Tests passed", value: tests[1] ? `${tests[0]}/${tests[1]}` : "—" },
                    { icon: Clock, label: "Time taken", value: `${data.time_taken_minutes} min` },
                    { icon: ps.total_violations ? ShieldAlert : ShieldCheck, label: "Warnings", value: ps.total_violations ?? 0 },
                  ].map((m, i) => (
                    <motion.div key={m.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 + i * 0.06 }}
                      className="rounded-xl border border-border bg-surface-sunken/40 px-3.5 py-3">
                      <p className="flex items-center gap-1.5 text-[11px] text-foreground-subtle"><m.icon size={12} /> {m.label}</p>
                      <p className="mt-1 font-mono text-lg font-semibold text-foreground">{m.value}</p>
                    </motion.div>
                  ))}
                </div>
              </div>
            </div>
          </Card>

          <Card className="mt-6 animate-slide-up">
            <CardHeader title="Question breakdown" description="Coding questions are judged on every test case, including hidden ones." icon={ListChecks} />
            <div className="mt-5 space-y-3">
              {data.questions.map((q, i) => {
                const [label, variant] = VERDICT_LABEL[q.verdict] || [q.verdict, "info"];
                return (
                  <motion.div key={q.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
                    className="rounded-xl border border-border p-4 transition-colors hover:border-border-strong">
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-foreground/[0.05] font-mono text-xs text-foreground-muted">{i + 1}</span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-foreground">{q.title}</p>
                        <p className="text-xs capitalize text-foreground-subtle">{q.type} · {q.difficulty}{q.language ? ` · ${q.language}` : ""}</p>
                      </div>
                      <Badge variant={variant}>{label}</Badge>
                      <span className={cn("w-14 text-right font-mono text-sm font-semibold", { success: "text-emerald-400", warning: "text-amber-400", danger: "text-red-400" }[scoreTone(q.score)])}>
                        {Math.round(q.score ?? 0)}%
                      </span>
                    </div>
                    {q.type === "coding" && q.total > 0 && (
                      <div className="mt-4 space-y-3 pl-10">
                        <div className="flex items-center gap-3">
                          <ProgressBar value={(q.passed / q.total) * 100} tone={q.passed === q.total ? "success" : q.passed ? "warning" : "danger"} />
                          <span className="whitespace-nowrap font-mono text-xs text-foreground-muted">{q.passed}/{q.total} tests</span>
                        </div>
                        {q.cases?.length > 0 && (
                          <div className="flex flex-wrap gap-1.5">
                            {q.cases.map((c) => (
                              <span key={c.index} title={`${c.status.replace(/_/g, " ")} · ${c.time_ms}ms`}
                                className={cn("flex h-6 items-center gap-1 rounded-md px-1.5 font-mono text-[10px]", c.passed ? "bg-emerald-500/10 text-emerald-400" : "bg-red-500/10 text-red-400")}>
                                {c.passed ? <CheckCircle2 size={11} /> : <XCircle size={11} />}
                                {c.hidden ? <EyeOff size={10} /> : `#${c.index + 1}`}
                              </span>
                            ))}
                          </div>
                        )}
                        {q.compile_output && <pre className="max-h-32 overflow-auto rounded-lg border border-border bg-surface-sunken/60 p-2.5 font-mono text-[11px] text-pink-300">{q.compile_output}</pre>}
                        {(q.hints || (q.time_complexity && q.time_complexity !== "N/A")) && (
                          <div className="flex flex-wrap gap-4 text-xs text-foreground-muted">
                            {q.time_complexity && q.time_complexity !== "N/A" && <span className="flex items-center gap-1.5"><Cpu size={12} /> {q.time_complexity} time · {q.space_complexity} space</span>}
                            {q.hints && <span className="flex items-start gap-1.5"><Lightbulb size={12} className="mt-0.5 text-amber-400" /> {q.hints}</span>}
                          </div>
                        )}
                      </div>
                    )}
                  </motion.div>
                );
              })}
            </div>
          </Card>
          <div className="mt-6 flex justify-center">
            <Button variant="secondary" icon={ArrowLeft} onClick={() => navigate("/student/dashboard")}>Back to assessments</Button>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
