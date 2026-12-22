import { useRef, useState } from "react";
import { motion, useInView, useReducedMotion } from "framer-motion";
import { EASE_OUT } from "./Motion";
import { cn } from "../../lib/cn";

const INK = "rgb(var(--foreground))";
const MUTED = "rgb(var(--foreground-muted))";
const SOFT = "rgb(var(--foreground-subtle))";
const ACCENT = "rgb(var(--accent))";
const PAPER = "rgb(var(--surface))";
const PAPER_2 = "rgb(var(--surface-raised))";
const RULE = "var(--border-strong)";

/* ───────────────────────── Code judge: data flow ───────────────────────── */

const J_NODES = [
  { id: "code", x: 24, y: 100, w: 152, h: 72, tag: "INPUT", name: "Candidate code", sub: "PY · JS · JAVA · C++ · C" },
  { id: "sample", x: 264, y: 8, w: 184, h: 48, tag: null, name: "Sample cases", sub: "visible, run any time", store: true },
  { id: "sandbox", x: 264, y: 100, w: 184, h: 72, tag: "RUNTIME", name: "Sandbox", sub: "5 s · 256 MB · no net", focal: true },
  { id: "hidden", x: 264, y: 216, w: 184, h: 48, tag: null, name: "Hidden cases", sub: "input never shown", store: true },
  { id: "compare", x: 536, y: 100, w: 168, h: 72, tag: "CHECK", name: "Compare", sub: "trims spaces, CRLF" },
  { id: "verdict", x: 792, y: 100, w: 144, h: 72, tag: "OUTPUT", name: "Verdict", sub: "pass / fail per case" },
];

const J_EDGES = [
  { id: "e1", from: "code", to: "sandbox", d: "M176 136 H264", head: "M257 131 L264 136 L257 141" },
  { id: "e2", from: "sample", to: "sandbox", d: "M356 56 V100", head: "M351 93 L356 100 L361 93", label: "ON RUN", lx: 366, ly: 82, anchor: "start" },
  { id: "e3", from: "hidden", to: "sandbox", d: "M356 216 V172", head: "M351 179 L356 172 L361 179", label: "ON SUBMIT", lx: 366, ly: 198, anchor: "start" },
  { id: "e4", from: "sandbox", to: "compare", d: "M448 136 H536", head: "M529 131 L536 136 L529 141", label: "STDOUT", lx: 492, ly: 124, anchor: "middle", accent: true },
  { id: "e5", from: "compare", to: "verdict", d: "M704 136 H792", head: "M785 131 L792 136 L785 141" },
];

const J_NOTES = {
  code: "The candidate writes in the browser editor. Python, JavaScript, Java, C++ and C are supported.",
  sample: "Sample cases are visible. Candidates run them as often as they like while they work.",
  sandbox: "Every run gets 5 seconds, 256 MB of memory and no network access.",
  hidden: "Hidden cases run on submit. The candidate sees pass or fail for each one, never the input.",
  compare: "Output is compared after trimming trailing spaces and normalising line endings, so formatting doesn't fail a correct answer.",
  verdict: "Pass or fail per case. The score reaches the company's dashboard as soon as the candidate submits.",
};

function labelWidth(s) {
  return s.length * 6.6 + 12;
}

export function JudgePipeline({ className }) {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: "-120px" });
  const reduce = useReducedMotion();
  const [on, setOn] = useState(null);
  const live = inView || reduce;

  const touches = (e) => on && (e.from === on || e.to === on);
  const edgeDim = (e) => on && !touches(e);
  const nodeDim = (n) => on && n.id !== on && !J_EDGES.some((e) => touches(e) && (e.from === n.id || e.to === n.id));

  return (
    <figure ref={ref} className={cn("w-full", className)}>
      <div className="overflow-x-auto pb-2 scrollbar-none">
        <svg viewBox="0 0 960 280" role="img" aria-labelledby="judge-title judge-desc" className="w-full min-w-[720px]">
          <title id="judge-title">How the code judge runs a submission</title>
          <desc id="judge-desc">
            Candidate code goes into a sandbox limited to 5 seconds, 256 MB and no network. Sample cases feed it on run, hidden cases on submit. Output is compared, then each case gets a pass or fail verdict.
          </desc>

          {/* connectors first, so boxes sit on top */}
          {J_EDGES.map((e, i) => (
            <g key={e.id} style={{ opacity: edgeDim(e) ? 0.2 : 1, transition: "opacity 200ms ease" }}>
              <motion.path
                d={e.d}
                fill="none"
                stroke={e.accent || touches(e) ? ACCENT : MUTED}
                strokeWidth={touches(e) ? 2 : 1.5}
                initial={reduce ? false : { pathLength: 0 }}
                animate={live ? { pathLength: 1 } : undefined}
                transition={{ duration: 0.6, ease: EASE_OUT, delay: 0.35 + i * 0.12 }}
              />
              <motion.path
                d={e.head}
                fill="none"
                stroke={e.accent || touches(e) ? ACCENT : MUTED}
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                initial={reduce ? false : { opacity: 0 }}
                animate={live ? { opacity: 1 } : undefined}
                transition={{ duration: 0.2, delay: 0.85 + i * 0.12 }}
              />
              {e.label && (
                <motion.g initial={reduce ? false : { opacity: 0 }} animate={live ? { opacity: 1 } : undefined} transition={{ delay: 0.9 + i * 0.12 }}>
                  <rect
                    x={e.anchor === "middle" ? e.lx - labelWidth(e.label) / 2 : e.lx - 4}
                    y={e.ly - 11}
                    width={labelWidth(e.label)}
                    height="15"
                    fill={PAPER}
                  />
                  <text x={e.anchor === "middle" ? e.lx : e.lx + 2} y={e.ly} textAnchor={e.anchor} fontSize="10" letterSpacing="0.08em" fontFamily="'Geist Mono', monospace" fill={e.accent ? ACCENT : SOFT}>
                    {e.label}
                  </text>
                </motion.g>
              )}
            </g>
          ))}

          {/* a submission travelling the main path; it passes behind each box */}
          {live && !reduce && (
            <motion.circle
              cy="136"
              r="4.5"
              fill={ACCENT}
              initial={{ cx: 176, opacity: 0 }}
              animate={{ cx: [176, 264, 448, 536, 704, 792], opacity: [0, 1, 1, 1, 1, 0] }}
              transition={{ duration: 3.2, ease: "linear", repeat: Infinity, repeatDelay: 0.9, delay: 1.6 }}
            />
          )}

          {J_NODES.map((n, i) => {
            const active = on === n.id;
            const stroke = n.focal || active ? ACCENT : RULE;
            return (
              <motion.g
                key={n.id}
                tabIndex={0}
                role="button"
                aria-label={`${n.name}: ${J_NOTES[n.id]}`}
                onMouseEnter={() => setOn(n.id)}
                onMouseLeave={() => setOn(null)}
                onFocus={() => setOn(n.id)}
                onBlur={() => setOn(null)}
                className="cursor-default outline-none"
                initial={reduce ? false : { opacity: 0 }}
                animate={live ? { opacity: nodeDim(n) ? 0.45 : 1 } : undefined}
                transition={{ duration: live && on === null && !reduce ? 0.5 : 0.2, delay: on === null && !reduce ? 0.1 + i * 0.08 : 0 }}
              >
                <rect x={n.x} y={n.y} width={n.w} height={n.h} rx="6" fill={PAPER} />
                <rect
                  x={n.x}
                  y={n.y}
                  width={n.w}
                  height={n.h}
                  rx="6"
                  fill={n.focal ? "var(--accent-muted)" : PAPER_2}
                  stroke={stroke}
                  strokeWidth={active ? 2 : n.focal ? 1.5 : 1}
                  strokeDasharray={n.store ? "4 3" : undefined}
                  style={{ transition: "stroke 200ms ease, stroke-width 200ms ease" }}
                />
                {n.tag ? (
                  <>
                    <rect x={n.x + 12} y={n.y + 10} width={n.tag.length * 6.4 + 10} height="14" rx="2" fill="none" stroke={n.focal ? ACCENT : RULE} />
                    <text x={n.x + 17} y={n.y + 20.5} fontSize="9" letterSpacing="0.08em" fontFamily="'Geist Mono', monospace" fill={n.focal ? ACCENT : SOFT}>{n.tag}</text>
                    <text x={n.x + 12} y={n.y + 44} fontSize="14" fontWeight="600" fill={INK} fontFamily="Geist, sans-serif">{n.name}</text>
                    <text x={n.x + 12} y={n.y + 61} fontSize="10.5" fontFamily="'Geist Mono', monospace" fill={MUTED}>{n.sub}</text>
                  </>
                ) : (
                  <>
                    <text x={n.x + 12} y={n.y + 21} fontSize="13" fontWeight="600" fill={INK} fontFamily="Geist, sans-serif">{n.name}</text>
                    <text x={n.x + 12} y={n.y + 37} fontSize="10.5" fontFamily="'Geist Mono', monospace" fill={MUTED}>{n.sub}</text>
                  </>
                )}
              </motion.g>
            );
          })}
        </svg>
      </div>
      <figcaption className="mt-3 flex min-h-[3rem] items-start gap-3 border-t border-border pt-3 text-sm leading-relaxed" aria-live="polite">
        <span className={cn("mt-[0.45em] h-1.5 w-1.5 shrink-0 rounded-full transition-colors duration-200", on ? "bg-accent" : "bg-foreground-subtle")} />
        <span className={on ? "text-foreground" : "text-foreground-muted"}>
          {on ? J_NOTES[on] : "Hover or tab to a box to read what that step does."}
        </span>
      </figcaption>
    </figure>
  );
}

/* ───────────────────────── Proctoring: session timeline ───────────────────────── */

const T0 = 120;
const T1 = 920;
const MINS = 45;
const tx = (m) => T0 + (m / MINS) * (T1 - T0);
const LANES = [
  { id: "cam", name: "Webcam", y: 64 },
  { id: "focus", name: "Focus", y: 120 },
  { id: "code", name: "Code", y: 176 },
];

// Positions are only for drawing. The diagram shows what kinds of event are kept, not a real session.
const EVENTS = [
  { lane: "cam", s: 11, e: 13, what: "Face out of frame", more: "Kept with how long it lasted" },
  { lane: "cam", s: 32, e: 35, what: "Face out of frame", more: "Too long out of frame ends the exam", focal: true },
  { lane: "focus", m: 8, what: "Tab switch", more: "Kept with the time spent away" },
  { lane: "focus", m: 23, what: "Window lost focus", more: "Kept with a timestamp" },
  { lane: "focus", m: 31, what: "Tab switch", more: "Repeated long ones end the exam", focal: true },
  { lane: "code", m: 15, what: "Code saved", more: "A snapshot is kept while they type" },
  { lane: "code", m: 27, what: "Code saved", more: "A snapshot is kept while they type" },
  { lane: "code", m: 42, what: "Submitted", more: "Hidden cases are judged", submit: true },
];
const laneY = (id) => LANES.find((l) => l.id === id).y;
const SWEEP = 2.6;

export function SessionTimeline({ className }) {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: "-120px" });
  const reduce = useReducedMotion();
  const live = inView || reduce;
  const [tip, setTip] = useState(null);

  const show = (ev) => setTip(ev);
  const hide = () => setTip(null);

  return (
    <figure ref={ref} className={cn("w-full", className)}>
      <div className="overflow-x-auto pb-2 scrollbar-none">
        <div className="relative min-w-[720px]">
          <svg viewBox="0 0 960 250" role="img" aria-labelledby="session-title session-desc" className="w-full">
            <title id="session-title">What an exam session log records</title>
            <desc id="session-desc">
              Webcam, focus and code events share one timeline from start to submit, so a reviewer can see what happened close together.
            </desc>

            {/* callout: the one pairing a reviewer should notice */}
            <motion.g initial={reduce ? false : { opacity: 0 }} animate={live ? { opacity: 1 } : undefined} transition={{ delay: reduce ? 0 : SWEEP + 0.2, duration: 0.4 }}>
              <path d={`M${tx(31) - 4} 46 V28 H${tx(31) - 24}`} fill="none" stroke={ACCENT} strokeWidth="1" />
              <text x={tx(31) - 30} y="32" textAnchor="end" fontSize="15" fontStyle="italic" fill={ACCENT} fontFamily="Charter, 'Iowan Old Style', Georgia, serif">
                close together: worth a look
              </text>
            </motion.g>

            {/* lanes */}
            {LANES.map((l) => (
              <g key={l.id}>
                <text x="24" y={l.y + 4} fontSize="12" fontWeight="600" fill={INK} fontFamily="Geist, sans-serif">{l.name}</text>
                <line x1={T0} x2={T1} y1={l.y} y2={l.y} stroke={RULE} strokeDasharray="2 4" />
              </g>
            ))}

            {/* time axis */}
            <line x1={T0} x2={T1} y1="208" y2="208" stroke={RULE} />
            <text x={T0} y="228" fontSize="11" fontFamily="Geist, sans-serif" fill={SOFT}>Exam starts</text>
            <text x={T1} y="228" textAnchor="end" fontSize="11" fontFamily="Geist, sans-serif" fill={SOFT}>Time runs out</text>

            {/* playhead */}
            {live && !reduce && (
              <motion.line
                y1="44"
                y2="208"
                stroke={ACCENT}
                strokeWidth="1"
                initial={{ x1: T0, x2: T0, opacity: 1 }}
                animate={{ x1: T1, x2: T1, opacity: [1, 1, 0] }}
                transition={{ duration: SWEEP, ease: [0.45, 0, 0.55, 1], opacity: { duration: SWEEP + 0.3, times: [0, 0.85, 1] } }}
              />
            )}

            {/* events */}
            {EVENTS.map((ev, i) => {
              const y = laneY(ev.lane);
              const at = ev.m ?? ev.s;
              const color = ev.focal ? ACCENT : INK;
              const active = tip === ev;
              const label = `${ev.what}. ${ev.more}`;
              return (
                <motion.g
                  key={i}
                  tabIndex={0}
                  role="button"
                  aria-label={label}
                  onMouseEnter={() => show(ev)}
                  onMouseLeave={hide}
                  onFocus={() => show(ev)}
                  onBlur={hide}
                  className="cursor-default outline-none"
                  initial={reduce ? false : { opacity: 0 }}
                  animate={live ? { opacity: 1 } : undefined}
                  transition={{ duration: 0.25, delay: reduce ? 0 : (at / MINS) * SWEEP }}
                >
                  {/* generous invisible hit area */}
                  <rect x={tx(at) - 10} y={y - 16} width={Math.max(20, ev.e ? tx(ev.e) - tx(ev.s) + 20 : 20)} height="32" fill="transparent" />
                  {ev.lane === "cam" && (
                    <rect x={tx(ev.s)} y={y - 7} width={Math.max(6, tx(ev.e) - tx(ev.s))} height="14" rx="2" fill={color} opacity={active ? 1 : 0.85} />
                  )}
                  {ev.lane === "focus" && <rect x={tx(ev.m) - 2} y={y - 11} width="4" height="22" rx="1" fill={color} />}
                  {ev.lane === "code" && (
                    <circle cx={tx(ev.m)} cy={y} r="5.5" fill={ev.submit ? INK : PAPER} stroke={INK} strokeWidth="1.5" />
                  )}
                  {active && (
                    <rect
                      x={tx(at) - 8}
                      y={y - 15}
                      width={ev.e ? tx(ev.e) - tx(ev.s) + 16 : 16}
                      height="30"
                      rx="4"
                      fill="none"
                      stroke={color}
                      strokeOpacity="0.5"
                    />
                  )}
                </motion.g>
              );
            })}
          </svg>

          {tip && (
            <div
              role="tooltip"
              className="pointer-events-none absolute z-10 w-max max-w-[15rem] -translate-x-1/2 -translate-y-[calc(100%_+_14px)] rounded-md border border-border-strong bg-surface-raised px-3 py-2 text-xs shadow-elevated-lg animate-fade-in"
              style={{ left: `${(tx(tip.m ?? tip.s) / 960) * 100}%`, top: `${(laneY(tip.lane) / 250) * 100}%` }}
            >
              <span className="font-medium text-foreground">{tip.what}</span>
              <span className="mt-0.5 block text-foreground-muted">{tip.more}</span>
            </div>
          )}
        </div>
      </div>
      <figcaption className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-border pt-3 text-xs text-foreground-muted">
        <span className="flex items-center gap-2"><span className="h-2.5 w-4 rounded-[2px] bg-foreground/85" />Out of frame</span>
        <span className="flex items-center gap-2"><span className="h-3 w-1 rounded-[1px] bg-foreground" />Tab switch or blur</span>
        <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full border-[1.5px] border-foreground" />Code saved · filled = submit</span>
        <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-[2px] bg-accent" />Worth a look</span>
        <span className="ml-auto text-foreground-subtle">Diagram, not a real session. Hover a mark.</span>
      </figcaption>
    </figure>
  );
}
