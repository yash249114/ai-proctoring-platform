import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, CheckCircle2, Clock, Fingerprint, Code2, GraduationCap, Link2, Mail, MapPin, Phone, Send } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Modal from "../components/ui/Modal";
import EmptyState from "../components/ui/EmptyState";
import { CardSkeleton } from "../components/ui/Skeleton";
import { showToast } from "../components/ui/Toast";
import { useAuth } from "../context/AuthContext";
import useApi from "../hooks/useApi";
import api from "../api/axios";
import { cn, errMsg, formatDate } from "../lib/cn";

const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : u ? `https://${u}` : "");

export default function TalentProfile() {
  const { albusId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { data: s, loading, error, refetch } = useApi(`/company/students/${albusId}`);
  const { data: assessments } = useApi("/company/assessments");
  const [open, setOpen] = useState(false);
  const [pick, setPick] = useState(null);
  const [sending, setSending] = useState(false);
  const invited = new Set((s?.invitations || []).map((i) => i.assessment_id));

  const send = async () => {
    setSending(true);
    try {
      const { data } = await api.post(`/company/students/${albusId}/invite`, { assessment_id: pick });
      showToast(data.message, data.email_sent ? "success" : "warning");
      setOpen(false); setPick(null);
      refetch({ silent: true });
    } catch (err) {
      showToast(errMsg(err, "Could not send"), "error");
    } finally { setSending(false); }
  };

  return (
    <DashboardLayout title="Student profile">
      <button onClick={() => navigate("/company/students")} className="mb-6 inline-flex items-center gap-1.5 text-[13px] text-foreground-muted hover:text-foreground"><ArrowLeft size={14} /> Back to search</button>
      {loading ? <CardSkeleton /> : error ? <Card><EmptyState icon={Fingerprint} title="Student not found" description={error} /></Card> : s && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="space-y-6">
            <Card className="relative overflow-hidden p-6 sm:p-8">
              <div className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-accent/20 blur-3xl" />
              <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-accent-gradient text-xl font-semibold text-white shadow-glow">
                  {s.name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase()}
                </div>
                <div className="min-w-0 flex-1">
                  <h1 className="text-2xl font-semibold tracking-tight text-foreground">{s.name}</h1>
                  <p className="mt-1 inline-flex items-center gap-1.5 font-mono text-sm text-accent"><Fingerprint size={14} />{s.albus_id}</p>
                  <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[13px] text-foreground-muted">
                    {s.college && <span className="inline-flex items-center gap-1.5"><GraduationCap size={14} />{s.college}{s.graduation_year ? ` · ${s.graduation_year}` : ""}</span>}
                    {s.location && <span className="inline-flex items-center gap-1.5"><MapPin size={14} />{s.location}</span>}
                  </div>
                </div>
                <Button icon={Send} onClick={() => setOpen(true)}>Send assessment link</Button>
              </div>
            </Card>

            <Card className="space-y-4">
              <CardHeader title="Details" />
              <dl className="grid gap-4 text-sm sm:grid-cols-2">
                {[["Degree", s.degree], ["Branch", s.branch], ["Email", s.email], ["Phone", s.phone], ["Member since", formatDate(s.member_since)]].map(([k, v]) => (
                  <div key={k}><dt className="text-xs text-foreground-subtle">{k}</dt><dd className="mt-0.5 text-foreground">{v || "—"}</dd></div>
                ))}
              </dl>
              {s.bio && <p className="border-t border-border pt-4 text-sm leading-relaxed text-foreground-muted">{s.bio}</p>}
              {s.skills?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 border-t border-border pt-4">
                  {s.skills.map((k) => <span key={k} className="rounded-md bg-accent/10 px-2 py-1 text-xs text-accent">{k}</span>)}
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                {s.email && <Button href={`mailto:${s.email}`} size="sm" variant="ghost" icon={Mail}>Email</Button>}
                {s.phone && <Button href={`tel:${s.phone}`} size="sm" variant="ghost" icon={Phone}>Call</Button>}
                {s.github && <Button href={safeUrl(s.github)} target="_blank" rel="noreferrer" size="sm" variant="ghost" icon={Code2}>GitHub</Button>}
                {s.linkedin && <Button href={safeUrl(s.linkedin)} target="_blank" rel="noreferrer" size="sm" variant="ghost" icon={Link2}>LinkedIn</Button>}
              </div>
            </Card>
          </div>

          <div className="space-y-6">
            <Card className="space-y-3">
              <CardHeader title={`With ${user?.company_name || "you"}`} description="Assessments sent and scores" />
              {s.invitations.length === 0 && s.results_with_you.length === 0 && <p className="text-sm text-foreground-subtle">Nothing sent yet.</p>}
              {s.invitations.map((i) => (
                <div key={i.assessment_id + i.sent_at} className="flex items-center gap-2 text-sm">
                  <Send size={13} className="text-foreground-subtle" /><span className="flex-1 truncate text-foreground">{i.assessment_title}</span>
                  <span className="text-xs text-foreground-subtle">{formatDate(i.sent_at)}</span>
                </div>
              ))}
              {s.results_with_you.map((r) => (
                <div key={r.submitted_at} className="flex items-center gap-2 text-sm">
                  <CheckCircle2 size={13} className="text-emerald-400" /><span className="flex-1 truncate text-foreground">{r.assessment_title}</span>
                  <span className="font-mono text-foreground">{Math.round(r.score)}%</span>
                </div>
              ))}
            </Card>
          </div>
        </div>
      )}

      <Modal isOpen={open} onClose={() => !sending && setOpen(false)} title={`${user?.company_name || "Your company"} · send assessment`}
        description={s ? `Choose an exam to send to ${s.name}. They get an email and it appears on their dashboard.` : ""}
        footer={<><Button variant="ghost" onClick={() => setOpen(false)}>Cancel</Button><Button icon={Send} loading={sending} disabled={!pick} onClick={send}>Send link</Button></>}>
        {!assessments?.length ? (
          <EmptyState compact title="No assessments yet" description="Create an assessment first." action={<Button size="sm" onClick={() => navigate("/company/assessments/create")}>New assessment</Button>} />
        ) : (
          <div className="space-y-2">
            {assessments.map((a, i) => {
              const sent = invited.has(a.id);
              return (
                <motion.button key={a.id} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
                  disabled={sent} onClick={() => setPick(a.id)}
                  className={cn("flex w-full items-center gap-3 rounded-xl border p-3 text-left transition-all",
                    pick === a.id ? "border-accent bg-accent/10" : "border-border hover:border-border-strong", sent && "cursor-not-allowed opacity-50")}>
                  <span className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-foreground/[0.06] font-mono text-xs text-foreground-muted">{i + 1}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium text-foreground">{a.title}</span>
                    <span className="mt-0.5 flex items-center gap-1 text-xs text-foreground-subtle"><Clock size={11} />{a.duration_minutes} min{sent ? " · already sent" : ""}</span>
                  </span>
                  {pick === a.id && <CheckCircle2 size={16} className="text-accent" />}
                </motion.button>
              );
            })}
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
