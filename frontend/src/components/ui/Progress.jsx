import { motion } from "framer-motion";
import useCountUp from "../../hooks/useCountUp";
import { cn } from "../../lib/cn";

const toneColor = {
  accent: "rgb(var(--accent))",
  success: "rgb(var(--success))",
  warning: "rgb(var(--warning))",
  danger: "rgb(var(--danger))",
  muted: "rgb(var(--foreground-subtle))",
};

export function ProgressBar({ value = 0, tone = "accent", className, indeterminate = false }) {
  return (
    <div className={cn("relative h-1.5 w-full overflow-hidden rounded-full bg-foreground/[0.07]", className)}>
      {indeterminate ? (
        <div className="absolute inset-y-0 left-0 w-full origin-left animate-progress-indeterminate rounded-full" style={{ background: toneColor[tone] }} />
      ) : (
        <motion.div
          className="h-full rounded-full"
          style={{ background: toneColor[tone] }}
          initial={{ width: 0 }}
          animate={{ width: `${Math.max(0, Math.min(100, value))}%` }}
          transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
        />
      )}
    </div>
  );
}

export function ScoreRing({ value = 0, size = 120, stroke = 9, tone = "accent", label, sublabel }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const n = useCountUp(value, 1200);
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgb(var(--foreground) / 0.07)" strokeWidth={stroke} />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={toneColor[tone]}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          initial={{ strokeDashoffset: c }}
          animate={{ strokeDashoffset: c - (Math.max(0, Math.min(100, value)) / 100) * c }}
          transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1] }}
          style={{ filter: `drop-shadow(0 0 8px ${toneColor[tone]})` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-mono text-2xl font-semibold tabular-nums text-foreground">{label ?? `${Math.round(n)}%`}</span>
        {sublabel && <span className="mt-0.5 text-[11px] text-foreground-muted">{sublabel}</span>}
      </div>
    </div>
  );
}
