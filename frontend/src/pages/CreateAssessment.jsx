import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Check, Clock, Search, ArrowRight, Library, Award, GripVertical, X, BookOpen, Plus } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Badge from "../components/ui/Badge";
import { Input, Textarea } from "../components/ui/Input";
import EmptyState from "../components/ui/EmptyState";
import { Skeleton } from "../components/ui/Skeleton";
import { FormError } from "../components/layout/AuthLayout";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import api from "../api/axios";
import { cn, errMsg } from "../lib/cn";

const diff = { easy: "passed", medium: "warning", hard: "failed" };
const PRESETS = [30, 45, 60, 90, 120];

export default function CreateAssessment() {
  const navigate = useNavigate();
  const { data: bank, loading } = useApi("/company/questions", { initial: [] });
  const [form, setForm] = useState({ title: "", description: "", duration_minutes: 60, scheduled_at: "" });
  const [selected, setSelected] = useState([]);
  const [query, setQuery] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const byId = useMemo(() => Object.fromEntries((bank || []).map((q) => [q.id, q])), [bank]);
  const filtered = (bank || []).filter((q) => q.title.toLowerCase().includes(query.toLowerCase()) || q.type.includes(query.toLowerCase()));
  const toggle = (id) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const points = selected.reduce((a, id) => a + (byId[id]?.points || 0), 0);

  const submit = async (e) => {
    e.preventDefault();
    if (!form.title.trim()) return setError("Give the assessment a title.");
    if (!selected.length) return setError("Select at least one question.");
    setSaving(true);
    setError("");
    try {
      const { data } = await api.post("/assessments/create", {
        ...form, duration_minutes: Number(form.duration_minutes), question_ids: selected, scheduled_at: form.scheduled_at || null,
      });
      showToast("Assessment created. Now invite candidates.", "success");
      navigate(`/company/assessments/${data.assessment_id}/send`);
    } catch (err) {
      setError(errMsg(err, "Failed to create assessment"));
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout>
      <PageHeader eyebrow="Assessments" title="New assessment" description="Pick questions from your bank, set a time limit, then invite candidates." />
      <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-6">
          <FormError>{error}</FormError>
          <Card className="space-y-4 animate-slide-up">
            <CardHeader title="Details" icon={BookOpen} />
            <Input label="Title" required placeholder="Backend Engineer — Screening" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <Textarea label="Instructions for candidates" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="What should candidates know before starting?" />
            <div>
              <p className="mb-1.5 text-[13px] font-medium text-foreground/90">Duration</p>
              <div className="flex flex-wrap items-center gap-2">
                {PRESETS.map((m) => (
                  <button key={m} type="button" onClick={() => setForm({ ...form, duration_minutes: m })}
                    className={cn("rounded-lg border px-3 py-1.5 font-mono text-xs transition-all", Number(form.duration_minutes) === m ? "border-accent/60 bg-accent/10 text-foreground" : "border-border text-foreground-muted hover:border-border-strong")}>
                    {m}m
                  </button>
                ))}
                <input type="number" min={5} max={600} className="input-field h-8 w-24 font-mono text-xs" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} aria-label="Custom duration in minutes" />
              </div>
            </div>
            <Input label="Scheduled for (optional)" type="datetime-local" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
          </Card>

          <Card className="animate-slide-up" padded={false}>
            <div className="flex flex-wrap items-center gap-3 border-b border-border p-5">
              <CardHeader title="Question bank" description={`${bank?.length || 0} available`} icon={Library} />
              <div className="group relative ml-auto w-full max-w-[240px]">
                <Search size={14} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-foreground-subtle" />
                <input className="input-field h-9 pl-8 text-[13px]" placeholder="Filter…" value={query} onChange={(e) => setQuery(e.target.value)} />
              </div>
            </div>
            <div className="max-h-[480px] overflow-y-auto p-2">
              {loading ? (
                <div className="space-y-2 p-2">{[0, 1, 2, 3].map((i) => <Skeleton key={i} variant="table-row" />)}</div>
              ) : !bank?.length ? (
                <EmptyState compact icon={Library} title="No questions yet" description="Create questions first, then come back." action={<Button size="sm" icon={Plus} to="/company/questions/create">New question</Button>} />
              ) : (
                filtered.map((q) => {
                  const on = selected.includes(q.id);
                  return (
                    <button key={q.id} type="button" onClick={() => toggle(q.id)}
                      className={cn("flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left transition-all", on ? "bg-accent/[0.08]" : "hover:bg-foreground/[0.03]")}>
                      <span className={cn("flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-all", on ? "scale-110 border-accent bg-accent text-white" : "border-border-strong")}>
                        {on && <Check size={12} />}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[13px] font-medium text-foreground">{q.title}</span>
                        <span className="block truncate text-xs text-foreground-subtle">{q.description}</span>
                      </span>
                      <Badge variant="accent">{q.type}</Badge>
                      <Badge variant={diff[q.difficulty] || "info"}>{q.difficulty}</Badge>
                      <span className="w-12 text-right font-mono text-xs text-foreground-muted">{q.points}pt</span>
                    </button>
                  );
                })
              )}
            </div>
          </Card>
        </div>

        <div>
          <Card className="animate-slide-up lg:sticky lg:top-20">
            <p className="text-[13px] font-medium text-foreground">Summary</p>
            <div className="mt-4 grid grid-cols-3 gap-2">
              {[["Questions", selected.length, BookOpen], ["Points", points, Award], ["Minutes", form.duration_minutes, Clock]].map(([l, v, I]) => (
                <div key={l} className="rounded-xl border border-border bg-surface-sunken/40 p-3">
                  <I size={13} className="text-foreground-subtle" />
                  <p className="mt-2 font-mono text-lg font-semibold text-foreground">{v}</p>
                  <p className="text-[11px] text-foreground-subtle">{l}</p>
                </div>
              ))}
            </div>
            <div className="mt-5 min-h-[60px] space-y-1.5">
              <AnimatePresence initial={false}>
                {selected.map((id, i) => byId[id] && (
                  <motion.div key={id} layout initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 8 }}
                    className="group flex items-center gap-2 rounded-lg border border-border px-2.5 py-2 text-[13px]">
                    <GripVertical size={12} className="text-foreground-subtle" />
                    <span className="font-mono text-xs text-foreground-subtle">{i + 1}</span>
                    <span className="min-w-0 flex-1 truncate text-foreground">{byId[id].title}</span>
                    <button type="button" onClick={() => toggle(id)} className="text-foreground-subtle opacity-0 transition-opacity hover:text-red-400 group-hover:opacity-100" aria-label="Remove"><X size={13} /></button>
                  </motion.div>
                ))}
              </AnimatePresence>
              {!selected.length && <p className="py-4 text-center text-xs text-foreground-subtle">No questions selected</p>}
            </div>
            <Button type="submit" className="mt-5 w-full" loading={saving} iconRight={ArrowRight}>Create & invite</Button>
          </Card>
        </div>
      </form>
    </DashboardLayout>
  );
}
