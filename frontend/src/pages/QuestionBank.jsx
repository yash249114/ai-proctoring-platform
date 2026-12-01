import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Plus, Search, Code2, Trash2, Library, FlaskConical, Award, Eye, EyeOff } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Badge from "../components/ui/Badge";
import Tabs from "../components/ui/Tabs";
import Modal from "../components/ui/Modal";
import EmptyState from "../components/ui/EmptyState";
import { CardSkeleton, Skeleton } from "../components/ui/Skeleton";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import useSpotlight from "../hooks/useSpotlight";
import api from "../api/axios";
import { errMsg, timeAgo } from "../lib/cn";

const diff = { easy: "passed", medium: "warning", hard: "failed" };

function QCard({ q, i, onOpen, onDelete }) {
  const onMove = useSpotlight();
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 12) * 0.03 }}
      onMouseMove={onMove} onClick={() => onOpen(q)} className="card spotlight card-interactive group flex cursor-pointer flex-col p-5">
      <div className="flex items-center gap-2">
        <Badge variant="accent">{q.type}</Badge>
        <Badge variant={diff[q.difficulty] || "info"}>{q.difficulty}</Badge>
        <button onClick={(e) => { e.stopPropagation(); onDelete(q); }} className="ml-auto rounded-lg p-1.5 text-foreground-subtle opacity-0 transition-all hover:bg-red-500/10 hover:text-red-400 group-hover:opacity-100" aria-label="Delete question">
          <Trash2 size={14} />
        </button>
      </div>
      <h3 className="mt-3 line-clamp-1 font-semibold text-foreground">{q.title}</h3>
      <p className="mt-1 line-clamp-2 min-h-[40px] text-sm text-foreground-muted">{q.description}</p>
      <div className="mt-4 flex items-center gap-4 border-t border-border pt-3 text-xs text-foreground-subtle">
        <span className="flex items-center gap-1"><Award size={12} /> {q.points} pts</span>
        {q.type === "coding" && <span className="flex items-center gap-1"><FlaskConical size={12} /> {q.test_case_count} tests</span>}
        <span className="ml-auto">{timeAgo(q.created_at)}</span>
      </div>
    </motion.div>
  );
}

export default function QuestionBank() {
  const { data, loading, refetch, setData } = useApi("/company/questions", { initial: [] });
  const [type, setType] = useState("all");
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(null);
  const [detail, setDetail] = useState(null);
  const [toDelete, setToDelete] = useState(null);
  const [busy, setBusy] = useState(false);

  const list = useMemo(() => (data || []).filter((q) => (type === "all" || (type === "coding" ? q.type === "coding" : q.type !== "coding")) && (q.title + " " + (q.tags || []).join(" ")).toLowerCase().includes(query.toLowerCase())), [data, type, query]);
  const counts = { all: data?.length || 0, coding: data?.filter((q) => q.type === "coding").length || 0 };

  const openQ = async (q) => {
    setOpen(q);
    setDetail(null);
    try { const { data: d } = await api.get(`/questions/${q.id}`); setDetail(d); } catch (e) { showToast(errMsg(e), "error"); }
  };
  const del = async () => {
    setBusy(true);
    try {
      await api.delete(`/questions/${toDelete.id}`);
      setData((d) => d.filter((x) => x.id !== toDelete.id));
      showToast("Question deleted", "success");
      setToDelete(null);
    } catch (e) { showToast(errMsg(e), "error"); } finally { setBusy(false); }
  };

  return (
    <DashboardLayout>
      <PageHeader eyebrow="Library" title="Question bank" description="Reusable questions for every assessment you build."
        actions={<Button icon={Plus} to="/company/questions/create">New question</Button>} />
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <Tabs value={type} onChange={setType} items={[{ value: "all", label: "All", count: counts.all }, { value: "coding", label: "Coding", icon: Code2, count: counts.coding }, { value: "mcq", label: "Multiple choice", count: counts.all - counts.coding }]} />
        <div className="group relative ml-auto w-full max-w-xs">
          <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-foreground-subtle group-focus-within:text-accent" />
          <input className="input-field h-9 pl-9 text-[13px]" placeholder="Search title or tag…" value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
      </div>
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{[0, 1, 2, 3, 4, 5].map((i) => <CardSkeleton key={i} />)}</div>
      ) : !list.length ? (
        <Card><EmptyState icon={Library} title={data?.length ? "No matches" : "Your bank is empty"} description={data?.length ? "Try a different filter." : "Create coding or multiple-choice questions to reuse across assessments."}
          action={!data?.length && <Button icon={Plus} to="/company/questions/create">Create a question</Button>} /></Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{list.map((q, i) => <QCard key={q.id} q={q} i={i} onOpen={openQ} onDelete={setToDelete} />)}</div>
      )}

      <Modal isOpen={!!open} onClose={() => setOpen(null)} title={open?.title} description={open && `${open.type} · ${open.difficulty} · ${open.points} pts`} size="lg">
        {!detail ? <div className="space-y-3"><Skeleton /><Skeleton width="w-2/3" /><Skeleton variant="card" /></div> : (
          <div className="space-y-5">
            <p className="whitespace-pre-wrap text-sm leading-relaxed text-foreground/85">{detail.description}</p>
            {detail.constraints && <pre className="rounded-xl border border-border bg-surface-sunken/60 p-3 font-mono text-xs text-foreground-muted">{detail.constraints}</pre>}
            {detail.options?.length > 0 && (
              <div className="space-y-1.5">{detail.options.map((o, i) => (
                <div key={i} className={`rounded-lg border px-3 py-2 text-sm ${o === detail.correct_answer ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-400" : "border-border text-foreground-muted"}`}>{String.fromCharCode(65 + i)}. {o}</div>
              ))}</div>
            )}
            {detail.test_cases?.length > 0 && (
              <div className="space-y-2">
                <p className="text-[13px] font-medium text-foreground">Test cases</p>
                {detail.test_cases.map((tc, i) => (
                  <div key={i} className="grid grid-cols-[auto_1fr_1fr] items-start gap-2 text-xs">
                    <span className="mt-2 flex items-center gap-1 font-mono text-foreground-subtle">{tc.hidden ? <EyeOff size={11} /> : <Eye size={11} />}#{i + 1}</span>
                    <pre className="overflow-auto rounded-lg border border-border bg-surface-sunken/60 p-2 font-mono">{tc.input || " "}</pre>
                    <pre className="overflow-auto rounded-lg border border-border bg-surface-sunken/60 p-2 font-mono">{tc.expected_output || " "}</pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Modal>
      <Modal isOpen={!!toDelete} onClose={() => setToDelete(null)} title="Delete question?" size="sm"
        footer={<><Button variant="ghost" onClick={() => setToDelete(null)}>Cancel</Button><Button variant="danger" loading={busy} onClick={del}>Delete</Button></>}>
        <p className="text-sm text-foreground-muted">“{toDelete?.title}” will be removed from your bank and from any assessment that uses it.</p>
      </Modal>
    </DashboardLayout>
  );
}
