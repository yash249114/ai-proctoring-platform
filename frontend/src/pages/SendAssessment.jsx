import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Plus, Trash2, Send, Upload, Users, Copy, Download, CheckCircle2, MailWarning, ArrowRight, Clock, FileText } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Badge from "../components/ui/Badge";
import Modal from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { FormError } from "../components/layout/AuthLayout";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import api from "../api/axios";
import { errMsg } from "../lib/cn";

const blank = () => ({ name: "", college_id: "", email: "" });

export default function SendAssessment() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: a, loading } = useApi(`/assessments/${id}`);
  const [rows, setRows] = useState([blank()]);
  const [bulk, setBulk] = useState("");
  const [showBulk, setShowBulk] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const setRow = (i, k, v) => setRows((r) => r.map((x, j) => (j === i ? { ...x, [k]: v } : x)));
  const valid = rows.filter((r) => r.name.trim() && r.college_id.trim() && /\S+@\S+\.\S+/.test(r.email));

  const importBulk = () => {
    const parsed = bulk.split(/\n+/).map((l) => l.split(/[,\t;]/).map((x) => x.trim())).filter((p) => p.length >= 3 && p[0] && !/^name$/i.test(p[0]))
      .map(([name, college_id, email]) => ({ name, college_id, email }));
    if (!parsed.length) return showToast("No rows found. Use: name, candidate id, email", "warning");
    setRows((r) => [...r.filter((x) => x.name || x.email || x.college_id), ...parsed]);
    setBulk("");
    setShowBulk(false);
    showToast(`Imported ${parsed.length} candidates`, "success");
  };

  const send = async () => {
    setError("");
    if (!valid.length) return setError("Add at least one candidate with a name, ID and valid email.");
    setSending(true);
    try {
      const { data } = await api.post(`/assessments/${id}/send`, { students: valid });
      setResult(data);
    } catch (e) {
      setError(errMsg(e, "Failed to send invitations"));
    } finally {
      setSending(false);
    }
  };

  const csv = () => {
    const lines = ["name,candidate_id,email,password,email_sent", ...(result?.students || []).map((s) => [s.name, s.college_id, s.email, s.password || "(existing account)", s.email_sent].join(","))];
    const url = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
    const el = document.createElement("a");
    el.href = url;
    el.download = `${a?.title || "assessment"}-credentials.csv`;
    el.click();
    URL.revokeObjectURL(url);
  };

  return (
    <DashboardLayout title="Invite candidates">
      <PageHeader eyebrow="Invite" title={loading ? <Skeleton width="w-64" height="h-8" /> : a?.title || "Assessment"}
        description={a && <span className="inline-flex items-center gap-4"><span className="flex items-center gap-1.5"><FileText size={13} /> {a.questions?.length} questions</span><span className="flex items-center gap-1.5"><Clock size={13} /> {a.duration_minutes} min</span></span>}
        actions={<Button variant="ghost" size="sm" onClick={() => navigate(`/company/results/${id}`)}>View results</Button>} />

      <Card className="animate-slide-up">
        <CardHeader title="Candidates" description="Each candidate gets a unique ID and password by email." icon={Users}
          action={<Button size="sm" variant="secondary" icon={Upload} onClick={() => setShowBulk(true)}>Paste CSV</Button>} />
        <div className="mt-5 space-y-2">
          <div className="hidden grid-cols-[1fr_180px_1fr_36px] gap-2 px-1 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle sm:grid">
            <span>Full name</span><span>Candidate ID</span><span>Email</span><span />
          </div>
          <AnimatePresence initial={false}>
            {rows.map((r, i) => (
              <motion.div key={i} layout initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, height: 0 }} className="grid gap-2 sm:grid-cols-[1fr_180px_1fr_36px]">
                <input className="input-field h-10" placeholder="Ada Lovelace" value={r.name} onChange={(e) => setRow(i, "name", e.target.value)} aria-label="Name" />
                <input className="input-field h-10 font-mono" placeholder="CS21B042" value={r.college_id} onChange={(e) => setRow(i, "college_id", e.target.value)} aria-label="Candidate ID" />
                <input className="input-field h-10" type="email" placeholder="ada@example.com" value={r.email} onChange={(e) => setRow(i, "email", e.target.value)} aria-label="Email" />
                <button onClick={() => setRows((x) => (x.length > 1 ? x.filter((_, j) => j !== i) : [blank()]))} className="flex h-10 items-center justify-center rounded-lg text-foreground-subtle transition-colors hover:bg-red-500/10 hover:text-red-400" aria-label="Remove row">
                  <Trash2 size={14} />
                </button>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-border pt-4">
          <Button size="sm" variant="ghost" icon={Plus} onClick={() => setRows((r) => [...r, blank()])}>Add candidate</Button>
          <span className="text-xs text-foreground-subtle">{valid.length} ready</span>
          <div className="ml-auto flex items-center gap-3">
            <FormError>{error}</FormError>
            <Button icon={Send} loading={sending} onClick={send} disabled={!valid.length}>Send {valid.length || ""} invitation{valid.length === 1 ? "" : "s"}</Button>
          </div>
        </div>
      </Card>

      <Modal isOpen={showBulk} onClose={() => setShowBulk(false)} title="Paste candidates" description="One per line: name, candidate id, email" size="lg"
        footer={<><Button variant="ghost" onClick={() => setShowBulk(false)}>Cancel</Button><Button onClick={importBulk}>Import</Button></>}>
        <textarea className="input-field min-h-[220px] font-mono text-[12px]" value={bulk} onChange={(e) => setBulk(e.target.value)}
          placeholder={"Ada Lovelace, CS21B001, ada@example.com\nAlan Turing, CS21B002, alan@example.com"} />
      </Modal>

      <Modal isOpen={!!result} onClose={() => setResult(null)} title="Invitations created" description={result?.message} size="xl"
        footer={<><Button variant="secondary" icon={Download} onClick={csv}>Download CSV</Button><Button iconRight={ArrowRight} onClick={() => navigate("/company/dashboard")}>Done</Button></>}>
        {result?.failed_emails?.length > 0 && (
          <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/[0.07] p-3 text-[13px] text-amber-400">
            <MailWarning size={15} className="mt-0.5 flex-shrink-0" /> Email delivery isn&apos;t configured or failed for {result.failed_emails.length} candidate(s). Share the credentials below directly.
          </div>
        )}
        <div className="overflow-hidden rounded-xl border border-border">
          <table className="w-full text-left text-[13px]">
            <thead><tr className="border-b border-border bg-foreground/[0.02] text-[11px] uppercase tracking-wider text-foreground-subtle"><th className="px-3 py-2">Name</th><th className="px-3 py-2">Candidate ID</th><th className="px-3 py-2">Password</th><th className="px-3 py-2">Email</th></tr></thead>
            <tbody>
              {result?.students?.map((s) => (
                <tr key={s.college_id} className="border-b border-border last:border-0">
                  <td className="px-3 py-2.5 text-foreground">{s.name}</td>
                  <td className="px-3 py-2.5 font-mono text-foreground-muted">{s.college_id}</td>
                  <td className="px-3 py-2.5">
                    {s.password ? (
                      <button onClick={() => { navigator.clipboard?.writeText(s.password); showToast("Password copied", "success", 1500); }} className="group inline-flex items-center gap-1.5 rounded-md bg-foreground/[0.05] px-2 py-0.5 font-mono text-foreground hover:bg-foreground/10">
                        {s.password} <Copy size={11} className="text-foreground-subtle group-hover:text-foreground" />
                      </button>
                    ) : <span className="text-xs text-foreground-subtle">Existing account</span>}
                  </td>
                  <td className="px-3 py-2.5">{s.email_sent ? <Badge variant="passed"><CheckCircle2 size={11} /> Sent</Badge> : <Badge variant="warning">Not sent</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </DashboardLayout>
  );
}
