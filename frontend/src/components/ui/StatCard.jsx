import { TrendingUp, TrendingDown } from "lucide-react";
import { CardSkeleton } from "./Skeleton";
import useCountUp from "../../hooks/useCountUp";
import useSpotlight from "../../hooks/useSpotlight";
import { cn } from "../../lib/cn";
import Tilt from "../three/Tilt";

const tones = {
  indigo: "text-violet-400 bg-violet-500/10 ring-violet-500/20",
  emerald: "text-emerald-400 bg-emerald-500/10 ring-emerald-500/20",
  blue: "text-sky-400 bg-sky-500/10 ring-sky-500/20",
  amber: "text-amber-400 bg-amber-500/10 ring-amber-500/20",
  red: "text-red-400 bg-red-500/10 ring-red-500/20",
};

function Animated({ value, suffix = "", decimals }) {
  const n = useCountUp(typeof value === "number" ? value : 0);
  if (typeof value !== "number") return value ?? "—";
  const d = decimals ?? (Number.isInteger(value) ? 0 : 1);
  return `${n.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d })}${suffix}`;
}

export default function StatCard({ label, value, suffix, icon, color = "indigo", trend, hint, onClick, loading, className }) {
  const onMove = useSpotlight();
  if (loading) return <CardSkeleton />;
  const Icon = typeof icon === "function" || icon?.render ? icon : null;
  return (
    <Tilt
      max={7}
      onMouseMove={onMove}
      className={cn("card spotlight group p-5 animate-slide-up", onClick && "cursor-pointer", className)}
      onClick={onClick}
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={onClick ? (e) => { if (e.key === "Enter" || e.key === " ") onClick(); } : undefined}
    >
      <div className="flex items-start justify-between gap-3">
        <p className="text-[13px] font-medium text-foreground-muted">{label}</p>
        {icon && (
          <div className={cn("tilt-pop flex h-8 w-8 items-center justify-center rounded-lg ring-1 ring-inset transition-transform duration-300 group-hover:scale-110", tones[color] || tones.indigo)}>
            {Icon ? <Icon size={15} /> : icon}
          </div>
        )}
      </div>
      <div className="mt-3 flex items-baseline gap-2">
        <p className="font-mono text-[28px] font-semibold leading-none tracking-tight text-foreground tabular-nums">
          <Animated value={value} suffix={suffix} />
        </p>
        {trend && (
          <span className={cn("flex items-center gap-0.5 text-xs font-medium", trend.direction === "up" ? "text-emerald-400" : "text-red-400")}>
            {trend.direction === "up" ? <TrendingUp size={13} /> : <TrendingDown size={13} />}
            {trend.value}
          </span>
        )}
      </div>
      {hint && <p className="mt-2 text-xs text-foreground-subtle">{hint}</p>}
    </Tilt>
  );
}
