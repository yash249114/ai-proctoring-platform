import { cn } from "../../lib/cn";

const badgeVariants = {
  active: "bg-emerald-500/10 text-emerald-400 ring-emerald-500/20",
  completed: "bg-indigo-500/10 text-indigo-400 ring-indigo-500/20",
  draft: "bg-zinc-500/10 text-zinc-400 ring-zinc-500/20",
  disqualified: "bg-red-500/10 text-red-400 ring-red-500/20",
  pending: "bg-amber-500/10 text-amber-400 ring-amber-500/20",
  passed: "bg-emerald-500/10 text-emerald-400 ring-emerald-500/20",
  failed: "bg-red-500/10 text-red-400 ring-red-500/20",
  submitted: "bg-sky-500/10 text-sky-400 ring-sky-500/20",
  verified: "bg-emerald-500/10 text-emerald-400 ring-emerald-500/20",
  warning: "bg-amber-500/10 text-amber-400 ring-amber-500/20",
  info: "bg-sky-500/10 text-sky-400 ring-sky-500/20",
  accent: "bg-violet-500/10 text-violet-400 ring-violet-500/20",
  neutral: "bg-foreground/[0.05] text-foreground-muted ring-border",
};

const dotColor = {
  active: "bg-emerald-400", passed: "bg-emerald-400", verified: "bg-emerald-400",
  disqualified: "bg-red-400", failed: "bg-red-400",
  pending: "bg-amber-400", warning: "bg-amber-400",
  submitted: "bg-sky-400", info: "bg-sky-400", completed: "bg-indigo-400", accent: "bg-violet-400",
};

export default function Badge({ variant = "draft", children, className = "", dot = false, pulse = false }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-medium capitalize ring-1 ring-inset",
        badgeVariants[variant] || badgeVariants.draft,
        className
      )}
    >
      {dot && (
        <span className="relative flex h-1.5 w-1.5">
          {pulse && <span className={cn("absolute inline-flex h-full w-full animate-ping rounded-full opacity-75", dotColor[variant] || "bg-zinc-400")} />}
          <span className={cn("relative inline-flex h-1.5 w-1.5 rounded-full", dotColor[variant] || "bg-zinc-400")} />
        </span>
      )}
      {children}
    </span>
  );
}

const statusMap = {
  active: "active", completed: "completed", draft: "draft", disqualified: "disqualified",
  submitted: "submitted", passed: "passed", failed: "failed", verified: "verified", pending: "pending",
  in_progress: "warning", not_started: "neutral",
};

export function StatusBadge({ status, label }) {
  const v = statusMap[status] || "info";
  return (
    <Badge variant={v} dot pulse={status === "active" || status === "in_progress"}>
      {label || String(status).replace(/_/g, " ")}
    </Badge>
  );
}
