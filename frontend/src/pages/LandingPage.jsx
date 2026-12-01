import { HeroScene, Tilt } from "../components/three";
import { useEffect, useState } from "react";
import { motion, useScroll, useTransform } from "framer-motion";
import {
  ArrowRight,
  Code2,
  ShieldCheck,
  Gauge,
  Library,
  BarChart3,
  Sparkles,
  Eye,
  Lock,
  EyeOff,
  Timer,
  CheckCircle2,
  XCircle,
  Cpu,
  Send,
  Users,
  FileCode2,
  Play,
  Network,
} from "lucide-react";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import useSpotlight from "../hooks/useSpotlight";
import { cn } from "../lib/cn";

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: (i = 0) => ({ opacity: 1, y: 0, transition: { duration: 0.7, delay: i * 0.08, ease: [0.16, 1, 0.3, 1] } }),
};

function Section({ id, eyebrow, title, description, children, className }) {
  return (
    <section id={id} className={cn("relative mx-auto max-w-6xl scroll-mt-24 px-6 py-24 sm:py-32", className)}>
      <motion.div initial="hidden" whileInView="show" viewport={{ once: true, margin: "-80px" }} className="mx-auto mb-14 max-w-2xl text-center">
        {eyebrow && (
          <motion.p variants={fadeUp} className="mb-3 text-xs font-medium uppercase tracking-[0.18em] text-accent">
            {eyebrow}
          </motion.p>
        )}
        <motion.h2 variants={fadeUp} custom={1} className="text-3xl font-semibold tracking-tight text-foreground sm:text-[44px] sm:leading-[1.08]">
          {title}
        </motion.h2>
        {description && (
          <motion.p variants={fadeUp} custom={2} className="mt-4 text-base leading-relaxed text-foreground-muted sm:text-lg">
            {description}
          </motion.p>
        )}
      </motion.div>
      {children}
    </section>
  );
}

const CODE = [
  ["k", "def "], ["f", "two_sum"], ["p", "(nums, target):"], ["n", ""],
  ["s", "    seen = {}"], ["n", ""],
  ["k", "    for "], ["p", "i, x "], ["k", "in "], ["f", "enumerate"], ["p", "(nums):"], ["n", ""],
  ["k", "        if "], ["p", "target - x "], ["k", "in "], ["p", "seen:"], ["n", ""],
  ["k", "            return "], ["p", "seen[target - x], i"], ["n", ""],
  ["s", "        seen[x] = i"], ["n", ""],
];

const tone = { k: "text-violet-400", f: "text-sky-300", p: "text-foreground/85", s: "text-foreground/85" };

function HeroIDE() {
  const [phase, setPhase] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setPhase((p) => (p + 1) % 6), 1100);
    return () => clearInterval(t);
  }, []);
  const lines = [];
  let cur = [];
  CODE.forEach(([t, s], i) => {
    if (t === "n") { lines.push(cur); cur = []; } else cur.push(<span key={i} className={tone[t]}>{s}</span>);
  });
  const cases = [
    { name: "Sample #1", ms: 18 },
    { name: "Sample #2", ms: 21 },
    { name: "Hidden #1", ms: 34, hidden: true },
    { name: "Hidden #2", ms: 41, hidden: true },
  ];
  return (
    <div className="relative mx-auto mt-16 max-w-5xl">
      <div className="absolute -inset-x-20 -top-20 bottom-0 -z-10 bg-[radial-gradient(ellipse_at_center,rgb(var(--accent)/0.28),transparent_65%)] blur-2xl" />
      <div className="border-beam rounded-2xl">
        <div className="overflow-hidden rounded-2xl border border-border-strong bg-surface-raised/90 shadow-elevated-lg backdrop-blur-xl">
          <div className="flex h-10 items-center gap-2 border-b border-border px-4">
            <span className="h-2.5 w-2.5 rounded-full bg-red-400/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
            <div className="ml-3 flex items-center gap-1.5 rounded-md bg-foreground/[0.05] px-2 py-0.5 font-mono text-[11px] text-foreground-muted">
              <FileCode2 size={12} /> solution.py
            </div>
            <div className="ml-auto flex items-center gap-2 text-[11px] text-foreground-subtle">
              <Timer size={12} /> 42:18
              <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2 py-0.5 text-emerald-400">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Proctored
              </span>
            </div>
          </div>
          <div className="grid md:grid-cols-[1.3fr_1fr]">
            <div className="border-border p-5 font-mono text-[12.5px] leading-6 md:border-r">
              {lines.map((l, i) => (
                <div key={i} className="flex">
                  <span className="mr-5 w-4 select-none text-right text-foreground-subtle/60">{i + 1}</span>
                  <span className="whitespace-pre">{l}</span>
                </div>
              ))}
              <div className="flex">
                <span className="mr-5 w-4 select-none text-right text-foreground-subtle/60">{lines.length + 1}</span>
                <span className="h-5 w-[2px] animate-pulse bg-accent" />
              </div>
            </div>
            <div className="flex flex-col bg-surface-sunken/50 p-4">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-medium text-foreground">Test results</span>
                <span className={cn("font-mono text-[11px] transition-colors", phase >= 5 ? "text-emerald-400" : "text-foreground-subtle")}>
                  {Math.min(phase, 4)}/4 passed
                </span>
              </div>
              <div className="space-y-2">
                {cases.map((c, i) => {
                  const state = phase > i ? "done" : phase === i ? "running" : "idle";
                  return (
                    <div
                      key={c.name}
                      className={cn(
                        "flex items-center gap-2.5 rounded-lg border px-3 py-2 text-xs transition-all duration-500",
                        state === "done" ? "border-emerald-500/25 bg-emerald-500/[0.06]" : "border-border bg-surface-raised/60"
                      )}
                    >
                      {state === "done" ? (
                        <CheckCircle2 size={14} className="text-emerald-400" />
                      ) : state === "running" ? (
                        <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-accent/30 border-t-accent" />
                      ) : (
                        <span className="h-3.5 w-3.5 rounded-full border border-border-strong" />
                      )}
                      <span className="text-foreground-muted">{c.name}</span>
                      {c.hidden && <EyeOff size={11} className="text-foreground-subtle" />}
                      <span className="ml-auto font-mono text-foreground-subtle">{state === "done" ? `${c.ms}ms` : "—"}</span>
                    </div>
                  );
                })}
              </div>
              <div className={cn("mt-auto pt-4 transition-all duration-500", phase >= 5 ? "opacity-100" : "translate-y-1 opacity-0")}>
                <div className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2.5 text-xs font-medium text-emerald-400">
                  <CheckCircle2 size={14} /> Accepted · score 100 · O(n)
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Feature({ icon: Icon, title, description, className, children }) {
  const onMove = useSpotlight();
  return (
    <motion.div variants={fadeUp} className={className}>
      <Tilt max={6} onMouseMove={onMove} className="card spotlight group flex h-full flex-col overflow-hidden p-6">
        <div className="tilt-pop mb-4 flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-surface-overlay text-accent transition-all duration-500 group-hover:scale-110 group-hover:border-accent/40 group-hover:shadow-glow">
          <Icon size={18} />
        </div>
        <h3 className="text-base font-semibold text-foreground">{title}</h3>
        <p className="mt-1.5 text-sm leading-relaxed text-foreground-muted">{description}</p>
        {children}
      </Tilt>
    </motion.div>
  );
}

const verdicts = [
  { label: "Accepted", cls: "text-emerald-400 bg-emerald-500/10 ring-emerald-500/25", icon: CheckCircle2 },
  { label: "Wrong answer", cls: "text-red-400 bg-red-500/10 ring-red-500/25", icon: XCircle },
  { label: "Time limit exceeded", cls: "text-amber-400 bg-amber-500/10 ring-amber-500/25", icon: Timer },
  { label: "Runtime error", cls: "text-orange-400 bg-orange-500/10 ring-orange-500/25", icon: Cpu },
  { label: "Compilation error", cls: "text-pink-400 bg-pink-500/10 ring-pink-500/25", icon: Code2 },
];

const langs = ["Python 3", "JavaScript", "Java 17", "C++17", "C17", "Hidden tests", "Weighted scoring", "Live webcam", "Tab tracking", "Auto-submit", "Instant results", "Question bank"];

export default function LandingPage() {
  const { scrollY } = useScroll();
  const heroY = useTransform(scrollY, [0, 600], [0, 80]);
  const heroOpacity = useTransform(scrollY, [0, 500], [1, 0.3]);
  const ideTilt = useTransform(scrollY, [0, 520], [22, 0]);
  const ideScale = useTransform(scrollY, [0, 520], [0.94, 1]);

  return (
    <MarketingLayout>
      {/* Hero */}
      <section className="relative overflow-hidden pt-36 sm:pt-44">
        <div className="pointer-events-none absolute inset-0 bg-grid mask-radial opacity-70" />
        <div className="pointer-events-none absolute left-1/2 top-0 h-[600px] w-[1000px] -translate-x-1/2 bg-[radial-gradient(ellipse_at_top,rgb(var(--accent)/0.22),transparent_60%)]" />
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1.6, delay: 0.2 }} className="pointer-events-none absolute inset-x-0 top-0 h-[820px]">
          <HeroScene className="h-full w-full" />
        </motion.div>
        <motion.div style={{ y: heroY, opacity: heroOpacity }} className="relative mx-auto max-w-6xl px-6 text-center">
          <motion.div initial="hidden" animate="show">
            <motion.a variants={fadeUp} href="#compiler" className="eyebrow group mx-auto transition-colors hover:border-border-strong hover:text-foreground">
              <span className="rounded-full bg-accent/15 px-1.5 py-px text-[10px] font-semibold uppercase tracking-wide text-accent">New</span>
              Sandboxed judge with hidden test cases
              <ArrowRight size={12} className="transition-transform group-hover:translate-x-0.5" />
            </motion.a>
            <motion.h1
              variants={fadeUp}
              custom={1}
              className="mx-auto mt-7 max-w-4xl text-[44px] font-semibold leading-[1.02] tracking-tightest text-foreground sm:text-7xl"
            >
              <span className="gradient-text">Hire engineers on</span>
              <br />
              <span className="accent-text">evidence, not guesswork.</span>
            </motion.h1>
            <motion.p variants={fadeUp} custom={2} className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-foreground-muted sm:text-lg">
              Albus runs real code against real test cases, watches the session with AI proctoring, and scores every candidate
              the moment they submit. One platform from question to offer.
            </motion.p>
            <motion.div variants={fadeUp} custom={3} className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Button to="/company/register" size="lg" iconRight={ArrowRight}>Start hiring free</Button>
              <Button to="/login" size="lg" variant="secondary" icon={Play}>Sign in to Albus</Button>
            </motion.div>
            <motion.p variants={fadeUp} custom={4} className="mt-5 text-xs text-foreground-subtle">
              No credit card · Set up your first assessment in under five minutes
            </motion.p>
          </motion.div>
          <div className="[perspective:1400px]">
            <motion.div initial={{ opacity: 0, y: 60 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1.1, delay: 0.35, ease: [0.16, 1, 0.3, 1] }}
              style={{ rotateX: ideTilt, scale: ideScale, transformOrigin: "50% 0%" }}>
              <HeroIDE />
            </motion.div>
          </div>
        </motion.div>
      </section>

      {/* Marquee */}
      <div className="relative mt-24 border-y border-border bg-surface-raised/30 py-5">
        <div className="mask-x overflow-hidden">
          <div className="flex w-max animate-marquee gap-12 pr-12">
            {[...langs, ...langs].map((l, i) => (
              <span key={i} className="flex items-center gap-2 whitespace-nowrap text-sm font-medium text-foreground-subtle">
                <span className="h-1 w-1 rounded-full bg-accent/60" /> {l}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Bento */}
      <Section
        id="product"
        eyebrow="Platform"
        title={<>Everything a hiring loop needs.<br className="hidden sm:block" /> <span className="text-foreground-muted">Nothing it doesn&apos;t.</span></>}
        description="Author questions, send credentials, proctor live, and read scored results without leaving one workspace."
      >
        <motion.div initial="hidden" whileInView="show" viewport={{ once: true, margin: "-60px" }} transition={{ staggerChildren: 0.07 }} className="grid gap-4 md:grid-cols-6">
          <Feature icon={Code2} title="A real compiler, not a text box" description="Every run compiles and executes in an isolated sandbox with CPU, memory and output limits. Verdicts you can defend." className="md:col-span-4">
            <div className="mt-6 flex flex-wrap gap-2">
              {verdicts.map((v) => (
                <span key={v.label} className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset", v.cls)}>
                  <v.icon size={12} /> {v.label}
                </span>
              ))}
            </div>
          </Feature>
          <Feature icon={Eye} title="Live AI proctoring" description="Webcam presence, tab switches and focus loss are logged in real time with automatic disqualification rules." className="md:col-span-2" />
          <Feature icon={Gauge} title="Instant, weighted scoring" description="Coding is scored by passed test cases, MCQs by key. Points per question roll up to one number." className="md:col-span-2" />
          <Feature icon={Library} title="Reusable question bank" description="Coding, aptitude, reasoning and verbal questions with sample and hidden test cases, ready to remix." className="md:col-span-2" />
          <Feature icon={BarChart3} title="Analytics that rank" description="Score distribution, pass rates and per-question breakdowns for every assessment." className="md:col-span-2" />
        </motion.div>
      </Section>

      {/* Judge */}
      <Section
        id="compiler"
        eyebrow="Code judge"
        title="Five languages. One verdict you can trust."
        description="Candidates run against sample cases while they work. On submit, Albus re-judges against hidden cases they never see."
      >
        <div className="grid items-center gap-6 lg:grid-cols-2">
          <motion.div initial="hidden" whileInView="show" viewport={{ once: true }} transition={{ staggerChildren: 0.08 }} className="space-y-3">
            {[
              { icon: Cpu, t: "Compile once, run many", d: "Sources compile a single time, then fan out across test cases in parallel." },
              { icon: EyeOff, t: "Hidden test cases", d: "Edge cases stay server-side. Candidates see pass/fail, never the input." },
              { icon: Lock, t: "Locked-down sandbox", d: "No network, capped memory, per-case time limits and output caps." },
              { icon: Network, t: "Whitespace-tolerant matching", d: "Trailing spaces and line endings never fail a correct answer." },
            ].map((x, i) => (
              <motion.div key={x.t} variants={fadeUp} custom={i} className="group flex gap-4 rounded-2xl border border-transparent p-4 transition-colors hover:border-border hover:bg-surface-raised/50">
                <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg border border-border bg-surface-overlay text-accent transition-transform group-hover:scale-110">
                  <x.icon size={16} />
                </div>
                <div>
                  <p className="font-medium text-foreground">{x.t}</p>
                  <p className="mt-0.5 text-sm text-foreground-muted">{x.d}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>
          <motion.div initial={{ opacity: 0, x: 30 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }} transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }} className="card overflow-hidden p-0">
            <div className="flex items-center justify-between border-b border-border px-5 py-3">
              <span className="text-sm font-medium text-foreground">Supported runtimes</span>
              <span className="font-mono text-[11px] text-foreground-subtle">5s · 256MB · no network</span>
            </div>
            {[
              ["Python", "3.x", "python", "#3776ab"],
              ["JavaScript", "Node 20+", "node", "#f7df1e"],
              ["Java", "17", "javac + java", "#e76f00"],
              ["C++", "17 · -O2", "g++", "#00599c"],
              ["C", "17 · -O2", "gcc", "#a8b9cc"],
            ].map(([n, v, c, col]) => (
              <div key={n} className="group flex items-center gap-4 border-b border-border px-5 py-3.5 transition-colors last:border-0 hover:bg-foreground/[0.02]">
                <span className="h-2 w-2 rounded-full" style={{ background: col, boxShadow: `0 0 12px ${col}` }} />
                <span className="w-28 text-sm font-medium text-foreground">{n}</span>
                <span className="font-mono text-xs text-foreground-muted">{v}</span>
                <span className="ml-auto font-mono text-xs text-foreground-subtle">{c}</span>
                <CheckCircle2 size={14} className="text-emerald-400 opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
            ))}
          </motion.div>
        </div>
      </Section>

      {/* How it works */}
      <Section eyebrow="Workflow" title="From question to shortlist in three steps.">
        <motion.div initial="hidden" whileInView="show" viewport={{ once: true }} transition={{ staggerChildren: 0.1 }} className="relative grid gap-4 md:grid-cols-3">
          <div className="pointer-events-none absolute left-[16%] right-[16%] top-[44px] hidden h-px bg-gradient-to-r from-transparent via-border-strong to-transparent md:block" />
          {[
            { icon: Library, t: "Build", d: "Write questions or import from a URL. Add sample and hidden test cases." },
            { icon: Send, t: "Invite", d: "Bundle questions into a timed assessment and send credentials in one click." },
            { icon: Users, t: "Decide", d: "Watch sessions live, then rank candidates by verified, weighted scores." },
          ].map((s, i) => (
            <motion.div key={s.t} variants={fadeUp} className="relative text-center">
              <div className="relative mx-auto mb-5 flex h-[88px] w-[88px] items-center justify-center rounded-3xl border border-border bg-surface-raised shadow-elevated">
                <s.icon size={26} className="text-accent" />
                <span className="absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full bg-accent-gradient font-mono text-[11px] font-semibold text-white shadow-glow">
                  {i + 1}
                </span>
              </div>
              <h3 className="text-lg font-semibold text-foreground">{s.t}</h3>
              <p className="mx-auto mt-1.5 max-w-xs text-sm text-foreground-muted">{s.d}</p>
            </motion.div>
          ))}
        </motion.div>
      </Section>

      {/* Security */}
      <Section id="security" eyebrow="Integrity" title="Proctoring that is strict, and fair." description="Signals are logged with timestamps and severity so reviewers see exactly what happened, and why.">
        <motion.div initial="hidden" whileInView="show" viewport={{ once: true }} transition={{ staggerChildren: 0.06 }} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { icon: Eye, t: "Webcam presence", d: "Face-away duration is measured continuously." },
            { icon: ShieldCheck, t: "Focus tracking", d: "Tab switches and window blur are recorded." },
            { icon: Timer, t: "Server-side timer", d: "Time remaining survives refreshes and reconnects." },
            { icon: Sparkles, t: "AI code review", d: "Optional LLM hints and complexity estimates." },
          ].map((x) => (
            <Feature key={x.t} icon={x.icon} title={x.t} description={x.d} />
          ))}
        </motion.div>
      </Section>

      {/* CTA */}
      <section className="relative mx-auto max-w-6xl px-6 pb-28">
        <div className="relative overflow-hidden rounded-3xl border border-border-strong bg-surface-raised px-6 py-16 text-center sm:px-16 sm:py-20">
          <div className="pointer-events-none absolute inset-0 bg-grid opacity-60 mask-radial" />
          <div className="pointer-events-none absolute -top-40 left-1/2 h-80 w-[700px] -translate-x-1/2 rounded-full bg-accent/30 blur-[100px]" />
          <div className="relative">
            <h2 className="mx-auto max-w-2xl text-3xl font-semibold tracking-tight text-foreground sm:text-5xl">Run your next technical screen on Albus.</h2>
            <p className="mx-auto mt-4 max-w-lg text-foreground-muted">Create a workspace, add a question, and send your first assessment today.</p>
            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Button to="/company/register" size="lg" iconRight={ArrowRight}>Create your workspace</Button>
              <Button to="/contact" size="lg" variant="ghost">Talk to us</Button>
            </div>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
