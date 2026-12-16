import { useState } from "react";
import { cn } from "../../lib/cn";

const NODES = [
  { x: 10, label: "Company", note: "writes the exam", tone: "accent" },
  { x: 210, label: "Email link", note: "or Albus ID invite", tone: "ink" },
  { x: 410, label: "Student", note: "sits the exam", tone: "teal" },
  { x: 610, label: "Judge", note: "sandbox, hidden cases", tone: "ink" },
  { x: 810, label: "Score", note: "plus session log", tone: "accent" },
];
const TONE = { accent: "var(--accent)", teal: "var(--accent-2)", ink: "var(--foreground)" };

/** Exam flow: animated connectors, nodes lift and show a note on hover/focus. */
export function FlowDiagram({ className }) {
  const [on, setOn] = useState(null);
  return (
    <svg viewBox="0 0 1000 150" role="img" aria-label="Exam flow: company, email link, student, judge, score" className={cn("w-full", className)}>
      {NODES.slice(0, -1).map((n, i) => (
        <line key={i} x1={n.x + 150} y1="60" x2={NODES[i + 1].x} y2="60" className="art-flow" stroke="rgb(var(--foreground-subtle))" strokeWidth="2" strokeDasharray="6 6" />
      ))}
      {NODES.map((n, i) => (
        <g
          key={n.label}
          tabIndex={0}
          onMouseEnter={() => setOn(i)}
          onMouseLeave={() => setOn(null)}
          onFocus={() => setOn(i)}
          onBlur={() => setOn(null)}
          className="art-node cursor-default outline-none"
          style={{ transform: on === i ? "translateY(-4px)" : "none" }}
        >
          <rect x={n.x} y="30" width="150" height="60" rx="8" fill="rgb(var(--surface-raised))" stroke={`rgb(${TONE[n.tone]})`} strokeWidth={on === i ? 2.5 : 1.5} />
          <text x={n.x + 75} y="66" textAnchor="middle" fontSize="16" fontWeight="600" fill="rgb(var(--foreground))" fontFamily="inherit">{n.label}</text>
          <text x={n.x + 75} y="122" textAnchor="middle" fontSize="13" fill="rgb(var(--foreground-muted))" opacity={on === i ? 1 : 0.0} className="art-note">{n.note}</text>
        </g>
      ))}
    </svg>
  );
}

const BARS = [
  ["Ninja", 72], ["Digital", 58], ["Prime", 84], ["Hackathon", 41], ["Aptitude", 66],
];

/** Small dashboard: bars grow in, rows highlight on hover. */
export function DashboardMock({ className }) {
  const [hot, setHot] = useState(null);
  return (
    <figure className={cn("rounded-lg border border-border-strong bg-surface-raised shadow-elevated-lg", className)}>
      <figcaption className="flex items-center justify-between border-b border-border px-4 py-2.5 text-xs text-foreground-muted">
        <span>Average score by exam</span>
        <span>Example data</span>
      </figcaption>
      <ul className="space-y-1 p-3">
        {BARS.map(([name, v], i) => (
          <li
            key={name}
            onMouseEnter={() => setHot(i)}
            onMouseLeave={() => setHot(null)}
            className={cn("grid grid-cols-[5.5rem_1fr_2.5rem] items-center gap-3 rounded-md px-2 py-2 text-sm transition-colors", hot === i && "bg-surface-overlay")}
          >
            <span className="text-foreground-muted">{name}</span>
            <span className="h-2.5 rounded-full bg-surface-sunken">
              <span
                className="art-bar block h-full rounded-full"
                style={{ width: `${v}%`, background: i % 2 ? "rgb(var(--accent-2))" : "rgb(var(--accent))", animationDelay: `${i * 90}ms`, opacity: hot === null || hot === i ? 1 : 0.45 }}
              />
            </span>
            <span className="text-right font-mono text-xs tabular-nums text-foreground">{v}%</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

/** Header spot illustration for dashboards (decorative). */
export function Spot({ className }) {
  return (
    <svg viewBox="0 0 240 120" aria-hidden="true" className={cn("art-spot", className)}>
      <rect x="8" y="14" width="150" height="92" rx="8" fill="rgb(var(--surface-raised))" stroke="var(--border-strong)" />
      <rect x="22" y="30" width="60" height="7" rx="3.5" fill="rgb(var(--foreground-subtle))" opacity=".5" />
      {[0, 1, 2, 3].map((i) => (
        <rect key={i} className="art-bar-v" x={24 + i * 30} y={96 - (28 + (i % 2 ? 22 : 8) + i * 6)} width="18" height={28 + (i % 2 ? 22 : 8) + i * 6} rx="3" fill={i % 2 ? "rgb(var(--accent-2))" : "rgb(var(--accent))"} style={{ animationDelay: `${i * 120}ms` }} />
      ))}
      <rect x="150" y="38" width="82" height="56" rx="8" fill="var(--accent-muted)" stroke="rgb(var(--accent))" strokeWidth="1.5" className="art-float" />
      <path d="M166 66l8 8 16-18" fill="none" stroke="rgb(var(--accent))" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" className="art-float" />
    </svg>
  );
}
