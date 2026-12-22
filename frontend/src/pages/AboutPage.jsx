import { motion } from "framer-motion";
import { ArrowRight, Scale, Zap, Lock, Heart } from "lucide-react";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";

const values = [
  { icon: Scale, t: "Fair by default", d: "Every candidate gets the same problem, the same limits and the same judge. Scores come from test cases, not impressions." },
  { icon: Zap, t: "Fast feedback", d: "Candidates can run their code while they work. Grading starts as soon as they submit." },
  { icon: Lock, t: "Secure by design", d: "Untrusted code runs in a locked-down sandbox with no network, capped memory and strict timeouts." },
  { icon: Heart, t: "Respect for candidates", d: "Clear rules up front, autosave, resumable sessions and a calm, focused interface." },
];

export default function AboutPage() {
  return (
    <MarketingLayout>
      <section className="relative mx-auto max-w-6xl px-6 pb-16 pt-36 text-center">
        <div className="pointer-events-none absolute inset-0 bg-grid mask-radial opacity-60" />
        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7 }} className="relative">
          <p className="text-xs font-medium uppercase tracking-[0.18em] text-accent">About Albus</p>
          <h1 className="mx-auto mt-4 max-w-3xl text-4xl font-semibold tracking-tight text-foreground sm:text-6xl">
            Technical hiring should measure <span className="accent-text">skill</span>, not stamina.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-foreground-muted">
            Albus is an assessment platform built around one idea: if you ask a candidate to write code, you should run it.
            We combine a real code judge with live proctoring so hiring teams can trust every number they see.
          </p>
        </motion.div>
      </section>
      <section className="mx-auto max-w-6xl px-6 pb-24">
        <div className="grid gap-4 sm:grid-cols-2">
          {values.map((v, i) => (
            <motion.div key={v.t} initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.08, duration: 0.6 }}>
              <Card spotlight interactive className="h-full p-7">
                <div className="mb-5 flex h-11 w-11 items-center justify-center rounded-xl border border-border bg-surface-overlay text-accent"><v.icon size={19} /></div>
                <h3 className="text-lg font-semibold text-foreground">{v.t}</h3>
                <p className="mt-2 text-sm leading-relaxed text-foreground-muted">{v.d}</p>
              </Card>
            </motion.div>
          ))}
        </div>
        <div className="mt-16 flex flex-col items-center gap-3 text-center">
          <p className="text-foreground-muted">Ready to see it in action?</p>
          <Button to="/company/register" size="lg" iconRight={ArrowRight}>Create a workspace</Button>
        </div>
      </section>
    </MarketingLayout>
  );
}
