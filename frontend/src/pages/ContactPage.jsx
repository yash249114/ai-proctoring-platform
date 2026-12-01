import { useState } from "react";
import { motion } from "framer-motion";
import { Mail, MessageSquare, Building2, User, Send, CheckCircle2, Clock, LifeBuoy } from "lucide-react";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import { Input, Textarea } from "../components/ui/Input";
import { FormError } from "../components/layout/AuthLayout";
import api from "../api/axios";
import { errMsg } from "../lib/cn";

export default function ContactPage() {
  const [form, setForm] = useState({ name: "", email: "", company: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/contact", form);
      setDone(data.message);
    } catch (err) {
      setError(errMsg(err, "Couldn't send your message"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <MarketingLayout>
      <section className="relative mx-auto max-w-6xl px-6 pb-24 pt-36">
        <div className="pointer-events-none absolute left-1/2 top-0 h-[400px] w-[800px] -translate-x-1/2 bg-[radial-gradient(ellipse_at_top,rgb(var(--accent)/0.18),transparent_60%)]" />
        <div className="relative grid gap-12 lg:grid-cols-[1fr_1.1fr]">
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
            <p className="text-xs font-medium uppercase tracking-[0.18em] text-accent">Contact</p>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight text-foreground sm:text-5xl">Let&apos;s talk hiring.</h1>
            <p className="mt-4 max-w-md text-foreground-muted">Questions about pricing, a pilot for your team, or a custom integration? Send a note and a human will reply.</p>
            <div className="mt-10 space-y-4">
              {[
                { icon: Clock, t: "Fast replies", d: "Usually within one business day." },
                { icon: LifeBuoy, t: "Something broken?", d: "Use the issue reporter for bugs.", href: "/report" },
                { icon: MessageSquare, t: "Pilots welcome", d: "We'll help you set up your first assessment." },
              ].map((x) => (
                <div key={x.t} className="flex gap-4">
                  <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl border border-border bg-surface-raised text-accent"><x.icon size={17} /></div>
                  <div>
                    <p className="font-medium text-foreground">{x.t}</p>
                    <p className="text-sm text-foreground-muted">{x.href ? <a className="underline-offset-4 hover:underline" href={x.href}>{x.d}</a> : x.d}</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1, duration: 0.6 }}>
            <Card className="p-7 shadow-elevated-lg">
              {done ? (
                <div className="py-12 text-center animate-scale-in">
                  <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/25"><CheckCircle2 size={26} /></div>
                  <h2 className="text-lg font-semibold text-foreground">Message sent</h2>
                  <p className="mt-1.5 text-sm text-foreground-muted">{done}</p>
                  <Button className="mt-6" variant="secondary" onClick={() => { setDone(""); setForm({ name: "", email: "", company: "", message: "" }); }}>Send another</Button>
                </div>
              ) : (
                <form onSubmit={submit} className="space-y-4">
                  <FormError>{error}</FormError>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <Input label="Name" icon={User} required value={form.name} onChange={set("name")} />
                    <Input label="Work email" type="email" icon={Mail} required value={form.email} onChange={set("email")} />
                  </div>
                  <Input label="Company" icon={Building2} value={form.company} onChange={set("company")} />
                  <Textarea label="How can we help?" required rows={6} value={form.message} onChange={set("message")} placeholder="Tell us about your hiring process…" />
                  <Button type="submit" className="w-full" size="lg" loading={loading} icon={Send}>Send message</Button>
                </form>
              )}
            </Card>
          </motion.div>
        </div>
      </section>
    </MarketingLayout>
  );
}
