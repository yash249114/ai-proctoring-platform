import { BarChart3, Target, Clock, CheckCircle2, ShieldAlert, Activity, Code2, Layers, FileText } from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, Cell, PieChart, Pie } from "recharts";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import StatCard from "../components/ui/StatCard";
import Card, { CardHeader } from "../components/ui/Card";
import EmptyState from "../components/ui/EmptyState";
import { ProgressBar } from "../components/ui/Progress";
import useApi from "../hooks/useApi";
import useChartColors from "../hooks/useChartColors";
import { ChartTooltip, ScoreCell } from "./CompanyDashboard";
import { scoreTone } from "../lib/cn";

const VERDICT = { accepted: "Accepted", wrong_answer: "Wrong answer", runtime_error: "Runtime error", time_limit_exceeded: "Time limit", compilation_error: "Compile error", memory_limit_exceeded: "Memory limit", not_attempted: "Not attempted", correct: "Accepted", partially_correct: "Partial" };
const EVENT = { tab_switch: "Tab switches", focus_loss: "Window blur", fullscreen_exit: "Left full screen", face_away: "Face not visible", camera_denied: "Camera blocked", phone_detected: "Phone detected", heartbeat_gap: "Connection gaps" };

function Empty({ icon = BarChart3, text = "Not enough data yet" }) {
  return <div className="flex h-full min-h-[180px] items-center justify-center"><EmptyState compact icon={icon} title={text} description="Charts fill in as candidates submit." /></div>;
}

export default function AnalyticsPage() {
  const { data, loading } = useApi("/company/analytics");
  const c = useChartColors();
  const t = data?.totals || {};
  const palette = [c.accent, c.accent2, c.success, c.warning, c.danger, c.info];
  const hasTimeline = data?.timeline?.some((d) => d.submissions);
  const axis = { stroke: c.text, fontSize: 11, tickLine: false, axisLine: false };

  return (
    <DashboardLayout title="Analytics">
      <PageHeader eyebrow="Analytics" title="Performance analytics" description="Computed from real submissions, judge verdicts and proctoring events." />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard loading={loading} label="Submissions" value={t.submissions ?? 0} icon={FileText} color="indigo" hint={`${t.sessions ?? 0} sessions`} />
        <StatCard loading={loading} label="Average score" value={t.avg_score ?? 0} suffix="%" icon={Target} color="emerald" />
        <StatCard loading={loading} label="Completion" value={t.completion_rate ?? 0} suffix="%" icon={CheckCircle2} color="blue" />
        <StatCard loading={loading} label="Avg. time" value={t.avg_time_minutes ?? 0} suffix="m" icon={Clock} color="amber" hint={`${t.disqualified ?? 0} disqualified`} />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <Card className="animate-slide-up xl:col-span-2">
          <CardHeader title="Activity" description="Submissions and average score, last 14 days" icon={Activity} />
          <div className="mt-4 h-64">
            {loading ? <div className="h-full shimmer rounded-xl" /> : !hasTimeline ? <Empty /> : (
              <ResponsiveContainer>
                <AreaChart data={data.timeline.map((d) => ({ ...d, day: d.date.slice(5) }))} margin={{ left: -20, right: 8, top: 8 }}>
                  <defs>
                    <linearGradient id="ga" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={c.accent} stopOpacity={0.35} /><stop offset="100%" stopColor={c.accent} stopOpacity={0} /></linearGradient>
                  </defs>
                  <CartesianGrid stroke={`rgb(${c.grid} / 0.6)`} strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="day" {...axis} />
                  <YAxis allowDecimals={false} {...axis} />
                  <Tooltip cursor={{ stroke: c.text, strokeDasharray: "3 3" }} content={<ChartTooltip />} />
                  <Area type="monotone" dataKey="submissions" name="submissions" stroke={c.accent} strokeWidth={2} fill="url(#ga)" animationDuration={900} />
                  <Area type="monotone" dataKey="avg_score" name="avg score" stroke={c.success} strokeWidth={2} fill="none" connectNulls animationDuration={900} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>

        <Card className="animate-slide-up">
          <CardHeader title="Judge verdicts" description="Across all coding answers" icon={Code2} />
          <div className="mt-4 h-64">
            {loading ? <div className="h-full shimmer rounded-xl" /> : !data?.verdicts?.length ? <Empty icon={Code2} /> : (
              <div className="flex h-full flex-col">
                <div className="h-40">
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie data={data.verdicts} dataKey="count" nameKey="verdict" innerRadius={44} outerRadius={66} paddingAngle={3} stroke="none" animationDuration={900}>
                        {data.verdicts.map((v, i) => <Cell key={v.verdict} fill={v.verdict === "accepted" || v.verdict === "correct" ? c.success : palette[(i + 3) % palette.length]} />)}
                      </Pie>
                      <Tooltip content={<ChartTooltip />} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="mt-2 space-y-1.5 overflow-y-auto">
                  {data.verdicts.map((v, i) => (
                    <div key={v.verdict} className="flex items-center gap-2 text-xs">
                      <span className="h-2 w-2 rounded-full" style={{ background: v.verdict === "accepted" || v.verdict === "correct" ? c.success : palette[(i + 3) % palette.length] }} />
                      <span className="flex-1 text-foreground-muted">{VERDICT[v.verdict] || v.verdict}</span>
                      <span className="font-mono text-foreground">{v.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card className="animate-slide-up">
          <CardHeader title="By question type" description="Average score per type" icon={Layers} />
          <div className="mt-4 h-56">
            {loading ? <div className="h-full shimmer rounded-xl" /> : !data?.by_type?.length ? <Empty icon={Layers} /> : (
              <ResponsiveContainer>
                <BarChart data={data.by_type} layout="vertical" margin={{ left: 10, right: 16 }}>
                  <CartesianGrid stroke={`rgb(${c.grid} / 0.6)`} strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} {...axis} />
                  <YAxis type="category" dataKey="type" width={90} {...axis} />
                  <Tooltip cursor={{ fill: c.cursor }} content={<ChartTooltip unit="%" />} />
                  <Bar dataKey="avg_score" name="avg" radius={[0, 6, 6, 0]} maxBarSize={22} animationDuration={900}>
                    {data.by_type.map((d, i) => <Cell key={d.type} fill={palette[i % palette.length]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>

        <Card className="animate-slide-up">
          <CardHeader title="Languages" description="Used in submitted coding answers" icon={Code2} />
          <div className="mt-5 space-y-3">
            {loading ? <div className="h-40 shimmer rounded-xl" /> : !data?.languages?.length ? <Empty icon={Code2} /> : (() => {
              const max = Math.max(...data.languages.map((l) => l.count));
              return data.languages.map((l) => (
                <div key={l.language}>
                  <div className="mb-1.5 flex justify-between text-xs"><span className="font-mono text-foreground">{l.language}</span><span className="text-foreground-subtle">{l.count}</span></div>
                  <ProgressBar value={(l.count / max) * 100} />
                </div>
              ));
            })()}
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1.5fr_1fr]">
        <Card className="animate-slide-up" padded={false}>
          <div className="p-5 pb-3"><CardHeader title="Question difficulty" description="Lowest average score first" icon={BarChart3} /></div>
          {loading ? <div className="m-5 h-40 shimmer rounded-xl" /> : !data?.per_question?.length ? <div className="p-5"><Empty /></div> : (
            <div className="divide-y divide-border">
              {data.per_question.slice(0, 8).map((q) => (
                <div key={q.id} className="flex items-center gap-3 px-5 py-3 transition-colors hover:bg-foreground/[0.02]">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-foreground">{q.title}</p>
                    <p className="text-xs capitalize text-foreground-subtle">{q.type}{q.difficulty ? ` · ${q.difficulty}` : ""} · {q.attempts} attempts</p>
                  </div>
                  <div className="hidden w-32 sm:block"><ProgressBar value={q.avg_score} tone={{ success: "success", warning: "warning", danger: "danger" }[scoreTone(q.avg_score)] || "accent"} /></div>
                  <ScoreCell value={q.avg_score} />
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="animate-slide-up">
          <CardHeader title="Proctoring events" description="All sessions" icon={ShieldAlert} />
          <div className="mt-5 space-y-3">
            {loading ? <div className="h-40 shimmer rounded-xl" /> : !data?.proctoring_events?.length ? <Empty icon={ShieldAlert} text="No events recorded" /> : (() => {
              const max = Math.max(...data.proctoring_events.map((e) => e.count));
              return data.proctoring_events.map((e) => (
                <div key={e.event}>
                  <div className="mb-1.5 flex justify-between text-xs"><span className="text-foreground-muted">{EVENT[e.event] || e.event.replace(/_/g, " ")}</span><span className="font-mono text-foreground">{e.count}</span></div>
                  <ProgressBar value={(e.count / max) * 100} tone="warning" />
                </div>
              ));
            })()}
          </div>
        </Card>
      </div>
    </DashboardLayout>
  );
}
