import { Link } from "react-router-dom";
import { Sparkles, Trophy, ShieldAlert, Flame, Lightbulb, CheckCircle2, AlertTriangle, ArrowUpRight, Cpu } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card, { CardHeader } from "../components/ui/Card";
import Badge from "../components/ui/Badge";
import EmptyState from "../components/ui/EmptyState";
import { Skeleton } from "../components/ui/Skeleton";
import useApi from "../hooks/useApi";
import { ScoreCell } from "./CompanyDashboard";
import { cn } from "../lib/cn";

function buildInsights(d) {
  const out = [];
  const t = d.totals;
  if (!t.submissions) return out;
  const hard = d.per_question.filter((q) => q.attempts >= 1 && q.avg_score < 40);
  if (hard.length) out.push({ tone: "warning", icon: Flame, title: `${hard.length} question${hard.length > 1 ? "s" : ""} below 40% average`, body: `“${hard[0].title}” is the hardest at ${hard[0].avg_score}%. Check its statement and test cases for ambiguity, or rebalance difficulty.` });
  const easy = d.per_question.filter((q) => q.attempts >= 3 && q.avg_score >= 95);
  if (easy.length) out.push({ tone: "info", icon: Lightbulb, title: `${easy.length} question${easy.length > 1 ? "s" : ""} barely discriminate`, body: `Nearly everyone scores full marks on “${easy[0].title}”. Add harder hidden cases to separate strong candidates.` });
  const ce = d.verdicts.find((v) => v.verdict === "compilation_error");
  const total = d.verdicts.reduce((a, v) => a + v.count, 0);
  if (ce && total && ce.count / total > 0.2) out.push({ tone: "warning", icon: Cpu, title: `${Math.round((100 * ce.count) / total)}% of coding answers fail to compile`, body: "Consider providing starter code or clarifying the expected input/output format." });
  const tle = d.verdicts.find((v) => v.verdict === "time_limit_exceeded");
  if (tle && total && tle.count / total > 0.15) out.push({ tone: "info", icon: Cpu, title: "Frequent time-limit verdicts", body: "Many solutions are correct but slow. That's a useful signal if performance matters; otherwise relax constraints." });
  if (t.sessions && t.completion_rate < 70) out.push({ tone: "warning", icon: AlertTriangle, title: `Only ${t.completion_rate}% of started sessions are submitted`, body: "Long durations or heavy question sets cause drop-off. Review timing for your largest assessments." });
  if (t.disqualified) out.push({ tone: "danger", icon: ShieldAlert, title: `${t.disqualified} session${t.disqualified > 1 ? "s" : ""} disqualified`, body: "Review the proctoring log on each result before making a decision." });
  if (!out.length) out.push({ tone: "success", icon: CheckCircle2, title: "Assessments look healthy", body: `Average score ${t.avg_score}% with ${t.completion_rate}% completion. No question or integrity outliers detected.` });
  return out;
}

const toneCls = {
  success: "border-emerald-500/20 bg-emerald-500/[0.04] text-emerald-400",
  info: "border-sky-500/20 bg-sky-500/[0.04] text-sky-400",
  warning: "border-amber-500/20 bg-amber-500/[0.04] text-amber-400",
  danger: "border-red-500/20 bg-red-500/[0.04] text-red-400",
};

export default function AIDashboard() {
  const { data, loading } = useApi("/company/analytics");
  const insights = data ? buildInsights(data) : [];

  return (
    <DashboardLayout title="Insights">
      <PageHeader scene="orb" eyebrow="Insights" title="Hiring intelligence"
        description="Signals derived from judge results and proctoring data: what's too hard, who stands out, and what needs review."
        actions={data && (data.ai_review_enabled ? <Badge variant="passed" dot pulse>AI code review on</Badge> : <Badge variant="neutral" dot>AI code review off</Badge>)} />

      <Card className="relative overflow-hidden animate-slide-up">
        <div className="pointer-events-none absolute -right-20 -top-20 h-60 w-60 rounded-full bg-accent/15 blur-[80px]" />
        <CardHeader title="Recommendations" description="Updated with every submission" icon={Sparkles} />
        <div className="relative mt-5 grid gap-3 md:grid-cols-2">
          {loading ? [0, 1].map((i) => <Skeleton key={i} height="h-24" variant="card" />) : !insights.length ? (
            <div className="md:col-span-2"><EmptyState compact icon={Sparkles} title="No submissions yet" description="Insights appear once candidates complete an assessment." /></div>
          ) : insights.map((i, k) => (
            <div key={k} style={{ animationDelay: `${k * 60}ms` }} className={cn("group rounded-xl border p-4 transition-all duration-300 hover:-translate-y-0.5 animate-slide-up", toneCls[i.tone])}>
              <div className="flex items-start gap-3">
                <i.icon size={16} className="mt-0.5 flex-shrink-0" />
                <div><p className="text-sm font-medium text-foreground">{i.title}</p><p className="mt-1 text-xs leading-relaxed text-foreground-muted">{i.body}</p></div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card className="animate-slide-up" padded={false}>
          <div className="p-5 pb-3"><CardHeader title="Top candidates" description="Highest overall scores" icon={Trophy} /></div>
          {loading ? <div className="m-5 h-40 shimmer rounded-xl" /> : !data?.top_candidates?.length ? <div className="p-5"><EmptyState compact icon={Trophy} title="No scored attempts" /></div> : (
            <div className="divide-y divide-border">
              {data.top_candidates.map((c, i) => (
                <Link key={i} to={`/company/results/${c.assessment_id}`} className="group flex items-center gap-3 px-5 py-3 transition-colors hover:bg-foreground/[0.02]">
                  <span className={cn("flex h-7 w-7 items-center justify-center rounded-full font-mono text-xs font-semibold", i === 0 ? "bg-amber-400/15 text-amber-400" : "bg-foreground/[0.05] text-foreground-muted")}>{i + 1}</span>
                  <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium text-foreground">{c.name}</p><p className="truncate text-xs text-foreground-subtle">{c.assessment} · {c.time_taken_minutes}m</p></div>
                  <ScoreCell value={c.score} />
                  <ArrowUpRight size={14} className="text-foreground-subtle opacity-0 transition-opacity group-hover:opacity-100" />
                </Link>
              ))}
            </div>
          )}
        </Card>

        <Card className="animate-slide-up" padded={false}>
          <div className="p-5 pb-3"><CardHeader title="Needs review" description="Sessions with integrity warnings" icon={ShieldAlert} /></div>
          {loading ? <div className="m-5 h-40 shimmer rounded-xl" /> : !data?.flagged_sessions?.length ? <div className="p-5"><EmptyState compact icon={CheckCircle2} title="Nothing flagged" description="No proctoring warnings so far." /></div> : (
            <div className="divide-y divide-border">
              {data.flagged_sessions.map((f, i) => (
                <Link key={i} to={`/company/results/${f.assessment_id}`} className="group flex items-center gap-3 px-5 py-3 transition-colors hover:bg-foreground/[0.02]">
                  <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium text-foreground">{f.name}</p><p className="truncate text-xs text-foreground-subtle">{f.assessment}{f.reason ? ` · ${f.reason}` : ""}</p></div>
                  {f.disqualified ? <Badge variant="disqualified">Disqualified</Badge> : <Badge variant="warning"><AlertTriangle size={11} /> {f.violations}</Badge>}
                  <ArrowUpRight size={14} className="text-foreground-subtle opacity-0 transition-opacity group-hover:opacity-100" />
                </Link>
              ))}
            </div>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}
