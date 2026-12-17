import { useRef, useState } from "react";
import { motion, useMotionValueEvent, useReducedMotion, useScroll, useSpring, useTransform } from "framer-motion";
import { cn } from "../../lib/cn";

const ease = [0.16, 1, 0.3, 1];

/** Thin reading-progress line under the nav. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 140, damping: 28, mass: 0.4 });
  return <motion.div aria-hidden="true" style={{ scaleX }} className="fixed inset-x-0 top-14 z-40 h-0.5 origin-left bg-accent" />;
}

/** Fades and lifts its children once as they enter the viewport. */
export function Reveal({ children, delay = 0, y = 24, className, as: Tag = "div" }) {
  const reduce = useReducedMotion();
  const M = motion[Tag];
  return (
    <M
      initial={reduce ? false : { opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-10% 0px" }}
      transition={{ duration: 0.7, delay, ease }}
      className={className}
    >
      {children}
    </M>
  );
}

/** Moves its children against the scroll for a slow parallax. */
export function Drift({ children, by = 40, className }) {
  const reduce = useReducedMotion();
  const { scrollY } = useScroll();
  const y = useTransform(scrollY, [0, 700], [0, reduce ? 0 : -by]);
  return <motion.div style={{ y }} className={className}>{children}</motion.div>;
}

/* ─── Horizontal story ─────────────────────────────────────────────── */

const STEPS = [
  { k: "Write", t: "Questions with a hidden half", d: "A coding question has sample cases the candidate can see and hidden cases they can't. Multiple choice questions take an answer key." },
  { k: "Send", t: "A link by email, or an Albus ID", d: "Pick the exam, set the time limit and email the link. If the student has an Albus ID, search it and send from their profile." },
  { k: "Take", t: "A timed room with a webcam check", d: "The timer runs on the server, so a refresh doesn't reset it. The page logs tab switches and the time the face is out of frame." },
  { k: "Judge", t: "Code that actually runs", d: "Submissions compile in a sandbox: 5 seconds, 256 MB, no network. On submit they run again against the hidden cases." },
  { k: "Read", t: "A score and a session log", d: "Scores arrive when the candidate submits. Open a row and the log sits next to the answers." },
];

function Art({ i, on }) {
  const c = (n) => ({ "data-a": "", style: { "--i": n } });
  const common = "step-art w-full max-w-md " + (on ? "on" : "");
  const stroke = "rgb(var(--border-strong))";
  const card = { fill: "rgb(var(--surface-raised))", stroke };
  const ink = "rgb(var(--foreground))";
  const mute = "rgb(var(--foreground-subtle))";
  const acc = "rgb(var(--accent))";
  const teal = "rgb(var(--accent-2))";
  const arts = [
    <svg key="0" viewBox="0 0 400 260" className={common} aria-hidden="true">
      <rect x="20" y="20" width="360" height="220" rx="10" {...card} />
      <g {...c(0)}><rect x="40" y="42" width="120" height="10" rx="5" fill={ink} opacity=".8" /></g>
      <g {...c(1)}><rect x="40" y="66" width="300" height="7" rx="3.5" fill={mute} opacity=".5" /><rect x="40" y="82" width="240" height="7" rx="3.5" fill={mute} opacity=".5" /></g>
      <g {...c(2)}><rect x="40" y="110" width="150" height="46" rx="6" fill="rgb(var(--surface-sunken))" /><text x="52" y="138" fontSize="13" fontFamily="monospace" fill={ink}>in: [2,7,11] 9</text></g>
      <g {...c(3)}><rect x="210" y="110" width="150" height="46" rx="6" fill="var(--accent-muted)" stroke={acc} strokeDasharray="4 4" /><text x="224" y="138" fontSize="13" fontFamily="monospace" fill={acc}>hidden case</text></g>
      <g {...c(4)}><rect x="40" y="176" width="90" height="30" rx="6" fill={teal} opacity=".16" stroke={teal} /><text x="56" y="196" fontSize="13" fill={teal} fontWeight="600">3 sample</text></g>
      <g {...c(5)}><rect x="146" y="176" width="90" height="30" rx="6" fill={acc} opacity=".12" stroke={acc} /><text x="164" y="196" fontSize="13" fill={acc} fontWeight="600">5 hidden</text></g>
    </svg>,
    <svg key="1" viewBox="0 0 400 260" className={common} aria-hidden="true">
      <g {...c(0)}><rect x="30" y="60" width="150" height="110" rx="10" {...card} /><path d="M30 70l75 52 75-52" fill="none" stroke={mute} strokeWidth="2" /></g>
      <g {...c(1)}><path d="M196 115h80" stroke={acc} strokeWidth="3" strokeLinecap="round" strokeDasharray="6 8" className="art-flow" /><path d="M268 104l14 11-14 11" fill="none" stroke={acc} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" /></g>
      <g {...c(2)}><rect x="290" y="70" width="86" height="90" rx="10" {...card} /><circle cx="333" cy="102" r="14" fill={teal} opacity=".2" stroke={teal} /><rect x="305" y="128" width="56" height="8" rx="4" fill={mute} opacity=".5" /></g>
      <g {...c(3)}><rect x="30" y="192" width="132" height="32" rx="16" fill="rgb(var(--surface-sunken))" stroke={stroke} /><text x="96" y="213" fontSize="14" fontFamily="monospace" textAnchor="middle" fill={ink}>a7k2m9x4qb</text></g>
    </svg>,
    <svg key="2" viewBox="0 0 400 260" className={common} aria-hidden="true">
      <rect x="20" y="20" width="360" height="220" rx="10" {...card} />
      <g {...c(0)}><rect x="20" y="20" width="360" height="34" rx="10" fill="rgb(var(--surface-overlay))" /><text x="38" y="42" fontSize="13" fill={ink}>Question 2 of 5</text><text x="362" y="42" fontSize="13" textAnchor="end" fontFamily="monospace" fill={acc}>38:12</text></g>
      <g {...c(1)}><rect x="38" y="72" width="220" height="7" rx="3.5" fill={mute} opacity=".5" /><rect x="38" y="90" width="180" height="7" rx="3.5" fill={mute} opacity=".5" /><rect x="38" y="108" width="200" height="7" rx="3.5" fill={mute} opacity=".5" /></g>
      <g {...c(2)}><rect x="280" y="66" width="82" height="62" rx="8" fill="rgb(var(--surface-sunken))" stroke={stroke} /><circle cx="321" cy="92" r="11" fill={mute} opacity=".4" /><circle cx="350" cy="76" r="4" fill="rgb(var(--danger))" className="art-float" /></g>
      <g {...c(3)}><rect x="38" y="148" width="324" height="70" rx="6" fill="rgb(var(--surface-sunken))" /><text x="52" y="172" fontSize="12" fontFamily="monospace" fill={ink}>for i, x in enumerate(nums):</text><text x="52" y="192" fontSize="12" fontFamily="monospace" fill={mute}>    if target - x in seen:</text></g>
    </svg>,
    <svg key="3" viewBox="0 0 400 260" className={common} aria-hidden="true">
      <rect x="20" y="20" width="360" height="220" rx="10" {...card} />
      {["Sample 1", "Sample 2", "Hidden 1", "Hidden 2", "Hidden 3"].map((n, k) => (
        <g key={n} {...c(k)}>
          <rect x="38" y={40 + k * 38} width="324" height="30" rx="6" fill="rgb(var(--surface-sunken))" />
          <text x="54" y={60 + k * 38} fontSize="13" fill={ink}>{n}</text>
          <text x="346" y={60 + k * 38} fontSize="13" textAnchor="end" fontFamily="monospace" fill={k === 3 ? "rgb(var(--danger))" : "rgb(var(--success))"}>{k === 3 ? "fail" : "pass"}</text>
        </g>
      ))}
    </svg>,
    <svg key="4" viewBox="0 0 400 260" className={common} aria-hidden="true">
      <rect x="20" y="20" width="360" height="220" rx="10" {...card} />
      <g {...c(0)}><text x="40" y="58" fontSize="13" fill={mute}>Score</text><text x="40" y="96" fontSize="38" fontFamily="Charter, Georgia, serif" fontWeight="600" fill={ink}>82%</text></g>
      {[56, 82, 40, 90].map((h, k) => (
        <g key={k} {...c(k + 1)}><rect x={190 + k * 44} y={110 - h * 0.7 + 30} width="28" height={h * 0.7} rx="4" fill={k % 2 ? teal : acc} /></g>
      ))}
      <g {...c(5)}><rect x="40" y="150" width="320" height="1" fill={stroke} /><text x="40" y="180" fontSize="12" fill={ink}>11:48  Tab switched, 2 s</text><text x="40" y="202" fontSize="12" fill={ink}>18:20  Face out of frame, 6 s</text></g>
    </svg>,
  ];
  return arts[i];
}

function Panel({ s, i, on }) {
  return (
    <div className="grid w-full items-center gap-10 px-6 md:grid-cols-[1fr_1.1fr] md:px-16">
      <div>
        <p className="font-display text-7xl leading-none text-accent/25">{String(i + 1).padStart(2, "0")}</p>
        <p className="mt-4 text-xs font-medium uppercase tracking-wider text-accent-2">{s.k}</p>
        <h3 className="mt-2 font-display text-3xl leading-tight text-foreground md:text-4xl">{s.t}</h3>
        <p className="mt-4 max-w-md leading-relaxed text-foreground-muted">{s.d}</p>
      </div>
      <div className="flex justify-center md:justify-end"><Art i={i} on={on} /></div>
    </div>
  );
}

export function HorizontalStory({ id }) {
  const reduce = useReducedMotion();
  const ref = useRef(null);
  const [active, setActive] = useState(0);
  const n = STEPS.length;
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const hold = 0.07;
  const inp = [], out = [];
  for (let k = 0; k < n; k++) {
    const c = k / (n - 1), o = `-${(k / n) * 100}%`;
    inp.push(Math.max(0, c - hold)); out.push(o);
    inp.push(Math.min(1, c + hold)); out.push(o);
  }
  const x = useTransform(scrollYProgress, inp, out);
  const fill = useTransform(scrollYProgress, [0, 1], [0, 1]);
  useMotionValueEvent(scrollYProgress, "change", (v) => setActive(Math.min(n - 1, Math.round(v * (n - 1)))));

  const stack = (
    <div className={cn("space-y-16 px-0 py-16", !reduce && "md:hidden")}>
      {STEPS.map((s, i) => <Reveal key={s.k}><Panel s={s} i={i} on /></Reveal>)}
    </div>
  );
  if (reduce) return <section id={id} className="scroll-mt-14 border-t border-border">{stack}</section>;

  return (
    <section id={id} className="scroll-mt-14 border-t border-border">
      {stack}
      <div ref={ref} className="relative hidden md:block" style={{ height: `${n * 90}vh` }}>
        <div className="sticky top-14 flex h-[calc(100vh-3.5rem)] flex-col overflow-hidden">
          <div className="mx-auto flex w-full max-w-6xl items-baseline justify-between px-6 pt-10">
            <h2 className="text-3xl text-foreground lg:text-4xl">One exam, start to finish</h2>
            <p className="text-sm text-foreground-subtle">Keep scrolling. The page moves sideways.</p>
          </div>
          <div className="relative flex flex-1 items-center">
            <motion.div style={{ x, width: `${n * 100}%` }} className="flex shrink-0">
              {STEPS.map((s, i) => (
                <div key={s.k} style={{ width: `${100 / n}%` }} className="flex shrink-0 items-center">
                  <div className="mx-auto w-full max-w-6xl"><Panel s={s} i={i} on={active === i} /></div>
                </div>
              ))}
            </motion.div>
          </div>
          <div className="mx-auto w-full max-w-6xl px-6 pb-8">
            <div className="relative h-px bg-border-strong">
              <motion.div style={{ scaleX: fill }} className="absolute inset-0 origin-left bg-accent" />
            </div>
            <ol className="mt-3 grid grid-cols-5 text-xs">
              {STEPS.map((s, i) => (
                <li key={s.k} className={cn("transition-colors duration-300", active === i ? "font-medium text-foreground" : "text-foreground-subtle")}>{i + 1}. {s.k}</li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ─── Session log ──────────────────────────────────────────────────── */

const LOG = [
  ["00:02", "Exam started", "info"],
  ["11:48", "Tab switched, 2 s", "warn"],
  ["18:20", "Face out of frame, 6 s", "warn"],
  ["31:05", "Window lost focus, 1 s", "warn"],
  ["44:12", "Submitted", "info"],
];

export function LogTimeline() {
  return (
    <figure className="rounded-lg border border-border-strong bg-surface-raised shadow-elevated-lg">
      <figcaption className="flex items-center justify-between border-b border-border px-4 py-2.5 text-xs text-foreground-muted">
        <span>Session log</span>
        <span>Example, not a real candidate</span>
      </figcaption>
      <ol className="relative p-3">
        <span aria-hidden="true" className="absolute bottom-6 left-[4.4rem] top-6 w-px bg-border-strong" />
        {LOG.map(([t, e, sev], i) => (
          <Reveal key={t} delay={i * 0.08} y={12} as="li" className="group relative grid grid-cols-[3.5rem_1.5rem_1fr] items-center gap-1 rounded-md px-2 py-2.5 text-sm transition-colors hover:bg-surface-overlay">
            <span className="font-mono text-xs tabular-nums text-foreground-muted">{t}</span>
            <span className={cn("mx-auto h-2.5 w-2.5 rounded-full ring-4 ring-surface-raised transition-transform group-hover:scale-125", sev === "warn" ? "bg-warning" : "bg-accent-2")} />
            <span className="text-foreground">{e}</span>
          </Reveal>
        ))}
      </ol>
    </figure>
  );
}

/* ─── Albus ID search demo ─────────────────────────────────────────── */

const IDS = [
  ["a7k2m9x4qb", "Sample student"], ["a7f31zr0cd", "Sample student"], ["a0p8w2k7ns", "Sample student"],
  ["b4x9c1t6ye", "Sample student"], ["k2m7q0v3hj", "Sample student"],
];

export function IdSearchDemo() {
  const [q, setQ] = useState("a7");
  const hits = q ? IDS.filter(([id]) => id.startsWith(q.toLowerCase())) : [];
  return (
    <div className="rounded-lg border border-border-strong bg-surface-raised p-4 shadow-elevated-lg">
      <label htmlFor="id-demo" className="text-xs font-medium uppercase tracking-wider text-foreground-subtle">Try the search</label>
      <input
        id="id-demo"
        value={q}
        onChange={(e) => setQ(e.target.value.replace(/[^a-z0-9]/gi, "").slice(0, 10))}
        placeholder="Type a1, b4, k2 ..."
        className="input-field mt-2 font-mono"
        autoComplete="off"
      />
      <ul className="mt-3 min-h-[9.5rem] divide-y divide-border" aria-live="polite">
        {hits.map(([id, n]) => (
          <li key={id} className="flex items-center justify-between py-2.5 text-sm transition-colors hover:text-accent">
            <span className="font-mono text-foreground"><mark className="bg-transparent font-semibold text-accent">{id.slice(0, q.length)}</mark>{id.slice(q.length)}</span>
            <span className="text-xs text-foreground-subtle">{n}</span>
          </li>
        ))}
        {q && hits.length === 0 && <li className="py-2.5 text-sm text-foreground-muted">No sample ID starts with that.</li>}
      </ul>
      <p className="mt-1 text-[11px] text-foreground-subtle">Made-up IDs. Real ones are searched from your company account.</p>
    </div>
  );
}
