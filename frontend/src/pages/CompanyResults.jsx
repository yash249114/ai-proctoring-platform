import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Users, Target, Trophy, ShieldAlert, Send, RefreshCw, CheckCircle2, XCircle, EyeOff, Download, Clock, AlertTriangle } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import StatCard from "../components/ui/StatCard";
import Card from "../components/ui/Card";
import Button from "../components/ui/Button";
import Badge, { StatusBadge } from "../components/ui/Badge";
import DataTable from "../components/ui/DataTable";
import Tabs from "../components/ui/Tabs";
import { ProgressBar } from "../components/ui/Progress";
import useApi from "../hooks/useApi";
import { ScoreCell } from "./CompanyDashboard";
import { cn, timeAgo } from "../lib/cn";

const EVENT_LABEL = { tab_switch: "Tab switch", focus_loss: "Window blur", fullscreen_exit: "Left full screen", face_away: "Face not visible", camera_denied: "Camera blocked", phone_detected: "Phone detected", fullscreen_exit_limit: "Full-screen limit" };

function Detail({ r }) {
  const qs = Object.entries(r.per_question_scores || {});
  return (
    <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
      <div>
        <p className="mb-3 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">Per question</p>
        {!qs.length ? <p className="text-sm text-foreground-muted">Not evaluated yet.</p> : (
          <div className="space-y-2.5">
            {qs.map(([qid, q]) => (
              <div key={qid} className="rounded-xl border border-border bg-surface/50 p-3">
                <div className="flex items-center gap-2">
                  <span className="min-w-0 flex-1 truncate text-[13px] font-medium text-foreground">{q.title || qid}</span>
                  {q.language && <span className="rounded bg-foreground/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-foreground-muted">{q.language}</span>}
                  <ScoreCell value={q.score} />
                </div>
                {q.type === "coding" && q.total > 0 && (
                  <div className="mt-2.5 flex items-center gap-3">
                    <ProgressBar value={(q.passed / q.total) * 100} tone={q.passed === q.total ? "success" : q.passed ? "warning" : "danger"} />
                    <div className="flex gap-1">
                      {(q.cases || []).map((c) => (
                        <span key={c.index} title={c.status} className={cn("flex h-5 w-5 items-center justify-center rounded", c.passed ? "bg-emerald-500/15 text-emerald-400" : "bg-red-500/15 text-red-400")}>
                          {c.hidden ? <EyeOff size={10} /> : c.passed ? <CheckCircle2 size={10} /> : <XCircle size={10} />}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {q.type !== "coding" && <p className="mt-1 text-xs capitalize text-foreground-subtle">{String(q.verdict).replace(/_/g, " ")}</p>}
                {q.hints && <p className="mt-2 text-xs text-foreground-muted">{q.hints}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
      <div>
        <p className="mb-3 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">Proctoring log</p>
        {r.disqualified && <div className="mb-3 rounded-lg border border-red-500/25 bg-red-500/[0.07] p-2.5 text-xs text-red-400">Disqualified: {r.disqualify_reason}</div>}
        {!r.proctor_log?.length ? (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/[0.05] p-3 text-xs text-emerald-400"><CheckCircle2 size={14} /> No proctoring events</div>
        ) : (
          <ol className="relative max-h-72 space-y-2.5 overflow-y-auto border-l border-border pl-4">
            {r.proctor_log.slice().reverse().map((e, i) => (
              <li key={i} className="relative text-xs">
                <span className={cn("absolute -left-[21px] top-1 h-2 w-2 rounded-full ring-4 ring-surface", e.severity === "high" || e.severity === "critical" ? "bg-red-400" : e.severity === "medium" ? "bg-amber-400" : "bg-foreground-subtle")} />
                <p className="text-foreground">{EVENT_LABEL[e.event] || e.event}{e.gap_seconds ? ` · ${e.gap_seconds}s away` : ""}{e.duration_seconds ? ` · ${e.duration_seconds}s` : ""}</p>
                <p className="text-foreground-subtle">{new Date(e.timestamp).toLocaleTimeString()}</p>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );
}

export default function CompanyResults() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data, loading, refetch } = useApi(`/company/results/${id}`);
  const [expanded, setExpanded] = useState(null);
  const [filter, setFilter] = useState("all");
  const s = data?.summary || {};
  const rows = (data?.results || []).filter((r) => filter === "all" || (filter === "flagged" ? r.violations > 0 || r.disqualified : r.status === filter));

  const exportCsv = () => {
    const lines = ["rank,name,candidate_id,email,score,time_minutes,violations,status", ...(data?.results || []).map((r, i) => [i + 1, r.student_name, r.college_id, r.student_email, r.total_score ?? "", r.time_taken_minutes ?? "", r.violations, r.status].join(","))];
    const url = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
    Object.assign(document.createElement("a"), { href: url, download: `${data?.assessment?.title || "results"}.csv` }).click();
    URL.revokeObjectURL(url);
  };

  const columns = [
    { header: "#", render: (r) => <span className="font-mono text-xs text-foreground-subtle">{(data?.results || []).indexOf(r) + 1}</span> },
    {
      header: "Candidate", accessor: "student_name",
      render: (r) => (
        <div className="flex items-center gap-3">
          <span className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-foreground/[0.06] text-[11px] font-semibold text-foreground-muted">{r.student_name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase()}</span>
          <div className="min-w-0"><p className="truncate font-medium text-foreground">{r.student_name}</p><p className="truncate text-xs text-foreground-subtle">{r.college_id} · {r.student_email}</p></div>
        </div>
      ),
    },
    { header: "Score", accessor: "total_score", render: (r) => <ScoreCell value={r.total_score} /> },
    { header: "Status", accessor: "status", render: (r) => <StatusBadge status={r.disqualified ? "disqualified" : r.status === "active" ? "in_progress" : r.status} /> },
    { header: "Time", accessor: "time_taken_minutes", render: (r) => <span className="font-mono text-xs text-foreground-muted">{r.time_taken_minutes != null ? `${r.time_taken_minutes}m` : "—"}</span> },
    { header: "Integrity", accessor: "violations", render: (r) => (r.violations ? <Badge variant="warning"><AlertTriangle size={11} /> {r.violations}</Badge> : <Badge variant="passed">Clean</Badge>) },
    { header: "Submitted", accessor: "submitted_at", render: (r) => <span className="text-xs text-foreground-subtle">{r.submitted_at ? timeAgo(r.submitted_at) : "—"}</span> },
  ];

  return (
    <DashboardLayout title="Results">
      <button onClick={() => navigate("/company/dashboard")} className="group mb-5 inline-flex items-center gap-1.5 text-[13px] text-foreground-muted hover:text-foreground">
        <ArrowLeft size={14} className="transition-transform group-hover:-translate-x-0.5" /> Overview
      </button>
      <PageHeader eyebrow="Results" title={data?.assessment?.title || "Assessment results"}
        description={data && <span className="inline-flex items-center gap-2"><StatusBadge status={data.assessment.status} /> {data.assessment.question_count} questions · {data.assessment.duration_minutes} min</span>}
        actions={<>
          <Button size="sm" variant="ghost" icon={RefreshCw} onClick={() => refetch()}>Refresh</Button>
          <Button size="sm" variant="secondary" icon={Download} onClick={exportCsv} disabled={!data?.results?.length}>Export</Button>
          <Button size="sm" icon={Send} to={`/company/assessments/${id}/send`}>Invite</Button>
        </>} />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard loading={loading} label="Candidates" value={s.assigned ?? 0} icon={Users} color="blue" hint={`${s.started ?? 0} started · ${s.completed ?? 0} completed`} />
        <StatCard loading={loading} label="Average score" value={s.avg_score ?? 0} suffix="%" icon={Target} color="indigo" />
        <StatCard loading={loading} label="Top score" value={s.top_score ?? 0} suffix="%" icon={Trophy} color="emerald" />
        <StatCard loading={loading} label="Disqualified" value={s.disqualified ?? 0} icon={ShieldAlert} color="red" />
      </div>
      <Card className="mt-6 animate-slide-up">
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <Tabs size="sm" value={filter} onChange={setFilter} items={[
            { value: "all", label: "All", count: data?.results?.length ?? 0 },
            { value: "submitted", label: "Submitted", icon: CheckCircle2 },
            { value: "active", label: "In progress", icon: Clock },
            { value: "flagged", label: "Flagged", icon: ShieldAlert },
          ]} />
        </div>
        <DataTable columns={columns} data={rows} loading={loading} keyField="session_id" searchable sortable paginated pageSize={12}
          searchPlaceholder="Search candidates…" expandedRow={expanded} onToggleExpand={setExpanded} renderExpanded={(r) => <Detail r={r} />}
          emptyIcon={Users} emptyTitle="No attempts yet" emptyDescription="Candidates appear here once they start the assessment."
          emptyAction={<Button size="sm" icon={Send} to={`/company/assessments/${id}/send`}>Invite candidates</Button>} />
      </Card>
    </DashboardLayout>
  );
}
