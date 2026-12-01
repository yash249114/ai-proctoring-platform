import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, Cell } from "recharts";
import {
  BookOpen, Users, Target, Activity, Plus, FileQuestion, Send, BarChart3, Trash2, RefreshCw, ArrowUpRight, ShieldAlert, ClipboardList,
} from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import StatCard from "../components/ui/StatCard";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import DataTable from "../components/ui/DataTable";
import { StatusBadge } from "../components/ui/Badge";
import Modal from "../components/ui/Modal";
import EmptyState from "../components/ui/EmptyState";
import { Skeleton } from "../components/ui/Skeleton";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import useChartColors from "../hooks/useChartColors";
import api from "../api/axios";
import { cn, errMsg, scoreTone, timeAgo } from "../lib/cn";

export function ChartTooltip({ active, payload, label, unit = "" }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-border-strong bg-surface-raised/95 px-3 py-2 text-xs shadow-elevated-lg backdrop-blur">
      <p className="text-foreground-muted">{label}</p>
      {payload.map((p) => (
        <p key={p.dataKey} className="mt-0.5 font-mono font-medium text-foreground">{p.value}{unit} <span className="font-sans font-normal text-foreground-subtle">{p.name}</span></p>
      ))}
    </div>
  );
}

const toneText = { success: "text-emerald-400", warning: "text-amber-400", danger: "text-red-400", muted: "text-foreground-subtle" };

export function ScoreCell({ value }) {
  if (value == null) return <span className="text-foreground-subtle">—</span>;
  return <span className={cn("font-mono font-medium tabular-nums", toneText[scoreTone(value)])}>{Math.round(value)}%</span>;
}

export default function CompanyDashboard() {
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useApi("/company/dashboard");
  const c = useChartColors();
  const [toDelete, setToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const s = data?.stats || {};
  const firstName = data?.company_name || "there";

  const confirmDelete = async () => {
    setDeleting(true);
    try {
      await api.delete(`/assessments/${toDelete.id}`);
      showToast("Assessment deleted", "success");
      setToDelete(null);
      refetch({ silent: true });
    } catch (e) {
      showToast(errMsg(e), "error");
    } finally {
      setDeleting(false);
    }
  };

  const columns = [
    {
      header: "Assessment",
      accessor: "title",
      render: (r) => (
        <div className="min-w-[200px]">
          <p className="font-medium text-foreground">{r.title}</p>
          <p className="mt-0.5 text-xs text-foreground-subtle">{r.question_count} questions · {r.duration_minutes} min</p>
        </div>
      ),
    },
    { header: "Status", accessor: "status", render: (r) => <StatusBadge status={r.status} /> },
    { header: "Submissions", accessor: "submissions", render: (r) => <span className="font-mono text-foreground-muted">{r.submissions}</span> },
    { header: "Avg score", accessor: "avg_score", render: (r) => <ScoreCell value={r.avg_score} /> },
    { header: "Created", accessor: "created_at", render: (r) => <span className="text-foreground-subtle">{timeAgo(r.created_at)}</span> },
    {
      header: "",
      align: "right",
      render: (r) => (
        <div className="flex items-center justify-end gap-1 opacity-70 transition-opacity group-hover:opacity-100" onClick={(e) => e.stopPropagation()}>
          <Button size="xs" variant="ghost" icon={BarChart3} onClick={() => navigate(`/company/results/${r.id}`)}>Results</Button>
          <Button size="xs" variant="secondary" icon={Send} onClick={() => navigate(`/company/assessments/${r.id}/send`)}>Invite</Button>
          <button onClick={() => setToDelete(r)} className="rounded-lg p-1.5 text-foreground-subtle transition-colors hover:bg-red-500/10 hover:text-red-400" aria-label="Delete assessment">
            <Trash2 size={14} />
          </button>
        </div>
      ),
    },
  ];

  return (
    <DashboardLayout>
      <PageHeader scene="knot"
        eyebrow="Overview"
        title={`Welcome back, ${firstName}`}
        description="Here's how your hiring pipeline is performing."
        actions={
          <>
            <Button variant="ghost" size="sm" icon={RefreshCw} onClick={() => refetch()} aria-label="Refresh">Refresh</Button>
            <Button variant="secondary" size="sm" icon={FileQuestion} to="/company/questions/create">New question</Button>
            <Button size="sm" icon={Plus} to="/company/assessments/create">New assessment</Button>
          </>
        }
      />

      {error && (
        <Card className="mb-6 border-red-500/30 text-sm text-red-400">{error} <button className="ml-2 underline" onClick={() => refetch()}>Retry</button></Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard loading={loading} label="Assessments" value={s.assessments ?? 0} icon={BookOpen} color="indigo" hint={`${s.active_assessments ?? 0} active`} />
        <StatCard loading={loading} label="Candidates" value={s.candidates ?? 0} icon={Users} color="blue" hint={`${s.active_sessions ?? 0} taking an exam now`} />
        <StatCard loading={loading} label="Average score" value={s.avg_score ?? 0} suffix="%" icon={Target} color="emerald" hint={`${s.submissions ?? 0} submissions`} />
        <StatCard loading={loading} label="Pass rate" value={s.pass_rate ?? 0} suffix="%" icon={Activity} color="amber" hint={`${s.flagged ?? 0} flagged by proctoring`} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <Card className="animate-slide-up">
          <CardHeader title="Score distribution" description="All submissions across assessments" icon={BarChart3} />
          <div className="mt-6 h-[240px]">
            {loading ? (
              <Skeleton className="h-full" />
            ) : (data?.stats?.submissions ?? 0) === 0 ? (
              <EmptyState compact icon={BarChart3} title="No submissions yet" description="Scores appear here as candidates finish." />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.score_distribution} margin={{ top: 4, right: 4, left: -24, bottom: 0 }}>
                  <defs>
                    <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={c.accentHover} />
                      <stop offset="100%" stopColor={c.accent} stopOpacity={0.45} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid vertical={false} stroke={c.grid} />
                  <XAxis dataKey="range" tickLine={false} axisLine={false} tick={{ fill: c.text, fontSize: 11 }} />
                  <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: c.text, fontSize: 11 }} />
                  <Tooltip cursor={{ fill: c.cursor }} content={<ChartTooltip />} />
                  <Bar dataKey="count" name="candidates" radius={[6, 6, 0, 0]} maxBarSize={56} animationDuration={900}>
                    {data.score_distribution.map((_, i) => <Cell key={i} fill="url(#bar)" />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>

        <Card className="animate-slide-up" padded={false}>
          <div className="p-5 pb-3">
            <CardHeader title="Recent submissions" description="Latest scored attempts" icon={ClipboardList} />
          </div>
          <div className="px-2 pb-2">
            {loading ? (
              <div className="space-y-2 p-3">{[0, 1, 2, 3].map((i) => <Skeleton key={i} variant="table-row" />)}</div>
            ) : !data?.recent_submissions?.length ? (
              <EmptyState compact icon={ClipboardList} title="Nothing yet" description="Invite candidates to an assessment to get started." />
            ) : (
              data.recent_submissions.map((r, i) => (
                <button
                  key={r.session_id}
                  onClick={() => navigate(`/company/results/${r.assessment_id}`)}
                  className="group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors hover:bg-foreground/[0.04]"
                  style={{ animation: `slideUp .5s cubic-bezier(.16,1,.3,1) ${i * 40}ms both` }}
                >
                  <span className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-foreground/[0.06] text-[11px] font-semibold text-foreground-muted">
                    {r.student_name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase()}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1.5 truncate text-[13px] font-medium text-foreground">
                      {r.student_name}
                      {r.violations > 0 && <ShieldAlert size={12} className="text-amber-400" />}
                    </span>
                    <span className="block truncate text-xs text-foreground-subtle">{r.assessment_title} · {timeAgo(r.submitted_at)}</span>
                  </span>
                  <ScoreCell value={r.total_score} />
                  <ArrowUpRight size={14} className="text-foreground-subtle opacity-0 transition-all group-hover:opacity-100" />
                </button>
              ))
            )}
          </div>
        </Card>
      </div>

      <Card className="mt-6 animate-slide-up">
        <CardHeader title="Assessments" description="Manage, invite candidates and review results" icon={BookOpen}
          action={<Button size="sm" variant="secondary" icon={Plus} to="/company/assessments/create">Create</Button>} />
        <div className="mt-5">
          <DataTable
            columns={columns}
            data={data?.assessments || []}
            loading={loading}
            searchable
            sortable
            paginated
            pageSize={8}
            searchPlaceholder="Search assessments…"
            onRowClick={(r) => navigate(`/company/results/${r.id}`)}
            emptyIcon={BookOpen}
            emptyTitle="No assessments yet"
            emptyDescription="Bundle questions into a timed assessment and invite candidates."
            emptyAction={<Button icon={Plus} to="/company/assessments/create">Create your first assessment</Button>}
          />
        </div>
      </Card>

      <Modal isOpen={!!toDelete} onClose={() => setToDelete(null)} title="Delete assessment?" size="sm"
        footer={<><Button variant="ghost" onClick={() => setToDelete(null)}>Cancel</Button><Button variant="danger" loading={deleting} onClick={confirmDelete}>Delete</Button></>}>
        <p className="text-sm text-foreground-muted">
          <span className="font-medium text-foreground">{toDelete?.title}</span> will be permanently removed. Existing submissions are kept.
        </p>
      </Modal>
    </DashboardLayout>
  );
}
