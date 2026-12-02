import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, BarChart3, Clock, Trophy } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card from "../components/ui/Card";
import Badge from "../components/ui/Badge";
import EmptyState from "../components/ui/EmptyState";
import { CardSkeleton } from "../components/ui/Skeleton";
import useApi from "../hooks/useApi";
import { cn, formatDate, scoreTone } from "../lib/cn";

const tone = { success: "text-emerald-400", warning: "text-amber-400", danger: "text-red-400", muted: "text-foreground-subtle" };

export default function StudentResults() {
  const navigate = useNavigate();
  const { data, loading, error } = useApi("/student/results");
  const rows = data?.results || [];
  const scored = rows.filter((r) => r.score != null && !r.disqualified);
  const avg = scored.length ? Math.round(scored.reduce((a, r) => a + r.score, 0) / scored.length) : null;
  const best = scored.length ? Math.round(Math.max(...scored.map((r) => r.score))) : null;

  return (
    <DashboardLayout>
      <PageHeader eyebrow="Results" title="Your results" description="Every exam you've submitted, with the score the judge gave it." />
      {error && <Card className="mb-6 text-sm text-red-400">{error}</Card>}
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        {[["Exams taken", rows.length, BarChart3], ["Average score", avg != null ? `${avg}%` : "—", Trophy], ["Best score", best != null ? `${best}%` : "—", Trophy]].map(([l, v, I]) => (
          <Card key={l} className="flex items-center gap-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent/10 text-accent"><I size={18} /></div>
            <div><p className="text-xs text-foreground-subtle">{l}</p><p className="font-mono text-xl font-semibold text-foreground">{v}</p></div>
          </Card>
        ))}
      </div>
      {loading ? <CardSkeleton /> : rows.length === 0 ? (
        <Card><EmptyState icon={Trophy} title="No results yet" description="Finish a live exam and your score appears here." /></Card>
      ) : (
        <Card padded={false} className="divide-y divide-border overflow-hidden">
          {rows.map((r, i) => (
            <motion.button key={r.session_id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
              onClick={() => navigate(`/results/${r.session_id}`)}
              className="group flex w-full items-center gap-4 px-5 py-4 text-left transition-colors hover:bg-foreground/[0.03]">
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-foreground">{r.assessment_title}</p>
                <p className="mt-0.5 flex flex-wrap items-center gap-x-3 text-xs text-foreground-subtle">
                  {r.company_name && <span>{r.company_name}</span>}
                  <span>{formatDate(r.submitted_at)}</span>
                  {r.time_taken_minutes > 0 && <span className="inline-flex items-center gap-1"><Clock size={11} />{r.time_taken_minutes} min</span>}
                </p>
              </div>
              {r.disqualified ? <Badge variant="disqualified">Disqualified</Badge> : (
                <span className={cn("font-mono text-lg font-semibold", tone[scoreTone(r.score)])}>{r.score != null ? `${Math.round(r.score)}%` : "…"}</span>
              )}
              <ArrowRight size={15} className="text-foreground-subtle transition-transform group-hover:translate-x-0.5" />
            </motion.button>
          ))}
        </Card>
      )}
    </DashboardLayout>
  );
}
