import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Clock, FileText, Play, RotateCcw, Trophy, Camera, Maximize, ShieldAlert, CalendarClock, CheckCircle2, Inbox, ArrowRight } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import { Tilt } from "../components/three";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import { StatusBadge } from "../components/ui/Badge";
import Modal from "../components/ui/Modal";
import EmptyState from "../components/ui/EmptyState";
import { CardSkeleton } from "../components/ui/Skeleton";
import { Checkbox } from "../components/ui/Input";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import useSpotlight from "../hooks/useSpotlight";
import api from "../api/axios";
import { cn, errMsg, formatDate, scoreTone } from "../lib/cn";

const tone = { success: "text-emerald-400", warning: "text-amber-400", danger: "text-red-400" };

function AssessmentCard({ a, i, onStart, onResults }) {
  const onMove = useSpotlight();
  const done = a.attempt_status === "completed" || a.attempt_status === "disqualified";
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: i * 0.06, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
    >
      <Tilt max={6} onMouseMove={onMove} className="card spotlight group flex h-full flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="tilt-pop flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-surface-overlay text-accent transition-transform duration-500 group-hover:scale-110">
          <FileText size={18} />
        </div>
        <div className="flex items-center gap-1.5">
          {a.live && !done && <span className="inline-flex items-center gap-1.5 rounded-full bg-red-500/10 px-2 py-0.5 text-[11px] font-medium text-red-400 ring-1 ring-inset ring-red-500/20"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-red-400" />Live</span>}
          <StatusBadge status={a.attempt_status} />
        </div>
      </div>
      {a.company_name && <p className="mt-4 text-[11px] font-medium uppercase tracking-[0.12em] text-accent">{a.company_name}</p>}
      <h3 className={cn("text-base font-semibold text-foreground", a.company_name ? "mt-1" : "mt-4")}>{a.title}</h3>
      <p className="mt-1 line-clamp-2 min-h-[40px] text-sm text-foreground-muted">{a.description || "Technical assessment"}</p>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-foreground-subtle">
        <span className="flex items-center gap-1.5"><Clock size={13} /> {a.duration_minutes} min</span>
        <span className="flex items-center gap-1.5"><FileText size={13} /> {a.question_count} questions</span>
        {a.scheduled_at && <span className="flex items-center gap-1.5"><CalendarClock size={13} /> {formatDate(a.scheduled_at)}</span>}
      </div>
      {a.question_types?.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {a.question_types.map((t) => (
            <span key={t} className="rounded-md bg-foreground/[0.05] px-2 py-0.5 text-[11px] capitalize text-foreground-muted">{t}</span>
          ))}
        </div>
      )}
      <div className="mt-5 flex items-center justify-between border-t border-border pt-4">
        {done ? (
          <>
            <span className="text-xs text-foreground-muted">
              Score{" "}
              <span className={cn("font-mono text-sm font-semibold", a.score != null ? tone[scoreTone(a.score)] : "text-foreground-subtle")}>
                {a.score != null ? `${Math.round(a.score)}%` : "Evaluating…"}
              </span>
            </span>
            <Button size="sm" variant="secondary" icon={Trophy} onClick={() => onResults(a)}>View results</Button>
          </>
        ) : (
          <>
            <span className="text-xs text-foreground-subtle">{a.attempt_status === "in_progress" ? "Your progress is saved" : "One attempt only"}</span>
            <Button size="sm" disabled={!a.live && a.attempt_status !== "in_progress"} icon={a.attempt_status === "in_progress" ? RotateCcw : Play} onClick={() => onStart(a)}>
              {a.attempt_status === "in_progress" ? "Resume" : "Start"}
            </Button>
          </>
        )}
      </div>
      </Tilt>
    </motion.div>
  );
}

export default function StudentDashboard() {
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useApi("/student/dashboard");
  const [pending, setPending] = useState(null);
  const [agreed, setAgreed] = useState(false);
  const [starting, setStarting] = useState(false);

  const list = data?.assessments || [];
  const open = list.filter((a) => a.attempt_status === "not_started" || a.attempt_status === "in_progress");
  const done = list.filter((a) => !open.includes(a));

  const start = async () => {
    setStarting(true);
    try {
      const { data: session } = await api.post("/exam/start", { assessment_id: pending.id });
      try { await document.documentElement.requestFullscreen?.(); } catch { /* user can enter later */ }
      navigate(`/exam/${session.session_id}`, { state: session });
    } catch (e) {
      showToast(errMsg(e, "Could not start the assessment"), "error");
      setStarting(false);
      refetch({ silent: true });
    }
  };

  const onStart = (a) => {
    if (a.attempt_status === "in_progress") { setPending(a); setAgreed(true); return; }
    setAgreed(false);
    setPending(a);
  };

  return (
    <DashboardLayout>
      <PageHeader scene="orb"
        eyebrow={data?.albus_id ? `Albus ID · ${data.albus_id}` : "Student"}
        title={data ? `Hi ${data.student_name?.split(" ")[0] || "there"}` : "Live exams"}
        description="Exams companies send you appear here. Each can be attempted once, with your webcam on."
        actions={<><Button size="sm" variant="secondary" icon={Trophy} onClick={() => navigate("/student/results")}>My results</Button><Button size="sm" variant="ghost" onClick={() => navigate("/student/profile")}>Edit profile</Button></>}
      />
      {error && <Card className="mb-6 text-sm text-red-400">{error}</Card>}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{[0, 1, 2].map((i) => <CardSkeleton key={i} />)}</div>
      ) : list.length === 0 ? (
        <Card><EmptyState icon={Inbox} title="No exams yet" description={`Share your Albus ID${data?.albus_id ? ` (${data.albus_id})` : ""} with recruiters. When a company sends you an exam, it shows up here and in your email.`} action={<Button size="sm" variant="secondary" onClick={() => navigate("/student/profile")}>Complete your profile</Button>} /></Card>
      ) : (
        <div className="space-y-10">
          {open.length > 0 && (
            <section>
              <h2 className="mb-4 flex items-center gap-2 text-sm font-medium text-foreground-muted"><Play size={14} /> Live and upcoming <span className="font-mono text-foreground-subtle">{open.length}</span></h2>
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {open.map((a, i) => <AssessmentCard key={a.id} a={a} i={i} onStart={onStart} onResults={() => {}} />)}
              </div>
            </section>
          )}
          {done.length > 0 && (
            <section>
              <h2 className="mb-4 flex items-center gap-2 text-sm font-medium text-foreground-muted"><CheckCircle2 size={14} /> Completed <span className="font-mono text-foreground-subtle">{done.length}</span></h2>
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {done.map((a, i) => <AssessmentCard key={a.id} a={a} i={i} onStart={() => {}} onResults={(x) => navigate(`/results/${x.session_id}`)} />)}
              </div>
            </section>
          )}
        </div>
      )}

      <Modal
        isOpen={!!pending}
        onClose={() => !starting && setPending(null)}
        title={pending?.attempt_status === "in_progress" ? "Resume assessment" : "Before you start"}
        description={pending?.title}
        footer={
          <>
            <Button variant="ghost" onClick={() => setPending(null)} disabled={starting}>Cancel</Button>
            <Button onClick={start} loading={starting} disabled={!agreed} iconRight={ArrowRight}>
              {pending?.attempt_status === "in_progress" ? "Resume" : "Start assessment"}
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          {[
            { icon: Clock, t: `${pending?.duration_minutes} minute timer`, d: "The clock keeps running if you close the tab. It auto-submits at zero." },
            { icon: Camera, t: "Webcam proctoring", d: "Allow camera access when prompted. Looking away for long periods is flagged." },
            { icon: Maximize, t: "Stay in full screen", d: "Switching tabs or windows is recorded. Repeated violations disqualify you." },
            { icon: ShieldAlert, t: "Your own work", d: "Code runs in a sandbox. Hidden test cases decide your final score." },
          ].map((x) => (
            <div key={x.t} className="flex gap-3 rounded-xl border border-border bg-surface-sunken/40 p-3">
              <x.icon size={16} className="mt-0.5 flex-shrink-0 text-accent" />
              <div>
                <p className="text-sm font-medium text-foreground">{x.t}</p>
                <p className="mt-0.5 text-[13px] text-foreground-muted">{x.d}</p>
              </div>
            </div>
          ))}
          {pending?.attempt_status !== "in_progress" && (
            <div className="pt-2"><Checkbox checked={agreed} onChange={setAgreed} label="I understand and agree to be proctored" /></div>
          )}
        </div>
      </Modal>
    </DashboardLayout>
  );
}
