import { useState } from "react";
import { motion } from "framer-motion";
import { Bug, Mail, Send, CheckCircle2, Code2, Video, KeyRound, HelpCircle } from "lucide-react";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import { Input, Textarea } from "../components/ui/Input";
import { FormError } from "../components/layout/AuthLayout";
import api from "../api/axios";
import session from "../lib/session";
import { cn, errMsg } from "../lib/cn";

const TYPES = [
  { id: "bug", label: "Bug", icon: Bug },
  { id: "editor", label: "Code editor", icon: Code2 },
  { id: "proctoring", label: "Proctoring", icon: Video },
  { id: "account", label: "Sign in", icon: KeyRound },
  { id: "other", label: "Other", icon: HelpCircle },
];

export default function ReportPage() {
  const [form, setForm] = useState({ email: session.get("email") || "", issue_type: "bug", description: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/report", form);
      setDone(data.message);
    } catch (err) {
      setError(errMsg(err, "Couldn't submit the report"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <MarketingLayout>
      <section className="relative mx-auto max-w-2xl px-6 pb-24 pt-36">
        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="mb-8 text-center">
          <p className="text-xs font-medium uppercase tracking-[0.18em] text-accent">Support</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight text-foreground">Report an issue</h1>
          <p className="mt-3 text-foreground-muted">Tell us what went wrong. Include steps to reproduce if you can.</p>
        </motion.div>
        <Card className="p-7 shadow-elevated-lg animate-slide-up">
          {done ? (
            <div className="py-10 text-center animate-scale-in">
              <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/25"><CheckCircle2 size={26} /></div>
              <h2 className="text-lg font-semibold text-foreground">Thanks for the report</h2>
              <p className="mt-1.5 text-sm text-foreground-muted">{done}</p>
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-5">
              <FormError>{error}</FormError>
              <div>
                <p className="mb-2 text-[13px] font-medium text-foreground/90">What&apos;s it about?</p>
                <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
                  {TYPES.map((t) => (
                    <button key={t.id} type="button" onClick={() => setForm({ ...form, issue_type: t.id })}
                      className={cn("flex flex-col items-center gap-1.5 rounded-xl border px-2 py-3 text-xs font-medium transition-all",
                        form.issue_type === t.id ? "border-accent/60 bg-accent/10 text-foreground shadow-glow" : "border-border text-foreground-muted hover:border-border-strong hover:text-foreground")}>
                      <t.icon size={16} className={form.issue_type === t.id ? "text-accent" : ""} /> {t.label}
                    </button>
                  ))}
                </div>
              </div>
              <Input label="Your email" type="email" icon={Mail} required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
              <Textarea label="Description" required rows={6} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="What happened? What did you expect?" />
              <Button type="submit" className="w-full" size="lg" loading={loading} icon={Send}>Submit report</Button>
            </form>
          )}
        </Card>
      </section>
    </MarketingLayout>
  );
}
