import { AlertTriangle, Send, Wifi, WifiOff, Clock, Maximize } from "lucide-react";
import { LogoMark } from "../ui/Logo";
import Button from "../ui/Button";
import { cn } from "../../lib/cn";

export default function ExamToolbar({ title, timeLeft, total, connectionStatus, latency, violationCount, answered, count, onSubmit, isFullscreen, onFullscreen }) {
  const pct = total ? Math.max(0, Math.min(100, (timeLeft / total) * 100)) : 0;
  const warn = timeLeft <= 300;
  const critical = timeLeft <= 60;
  const h = Math.floor(timeLeft / 3600);
  const m = Math.floor((timeLeft % 3600) / 60);
  const s = timeLeft % 60;
  const clock = `${h ? `${h}:` : ""}${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  const conn = { connected: ["bg-emerald-400", "Live"], connecting: ["bg-amber-400", "Connecting"], disconnected: ["bg-red-400", "Offline"] }[connectionStatus] || ["bg-red-400", "Offline"];

  return (
    <header className="relative flex h-14 flex-shrink-0 items-center gap-3 border-b border-border bg-surface-raised/80 px-3 backdrop-blur-xl sm:px-4">
      <LogoMark size={26} />
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold text-foreground">{title}</p>
        <p className="hidden text-[11px] text-foreground-subtle sm:block">{answered}/{count} answered</p>
      </div>

      <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2">
        <div
          className={cn(
            "flex items-center gap-2 rounded-xl border px-3 py-1.5 font-mono text-[15px] font-semibold tabular-nums transition-colors",
            critical ? "animate-pulse border-red-500/40 bg-red-500/10 text-red-400" : warn ? "border-amber-500/40 bg-amber-500/10 text-amber-400" : "border-border bg-surface-overlay/60 text-foreground"
          )}
          role="timer"
          aria-label="Time remaining"
        >
          <Clock size={14} className="opacity-70" />
          {clock}
        </div>
      </div>

      <div className="ml-auto flex items-center gap-2">
        <div className="hidden items-center gap-1.5 rounded-lg border border-border px-2 py-1 text-[11px] text-foreground-muted md:flex" title={latency ? `${latency}ms` : undefined}>
          {connectionStatus === "connected" ? <Wifi size={12} /> : <WifiOff size={12} className="text-red-400" />}
          <span className={cn("h-1.5 w-1.5 rounded-full", conn[0], connectionStatus === "connecting" && "animate-pulse")} />
          {conn[1]}
          {connectionStatus === "connected" && latency > 0 && <span className="font-mono text-foreground-subtle">{latency}ms</span>}
        </div>
        {violationCount > 0 && (
          <div className="flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-[11px] font-medium text-amber-400" title="Proctoring warnings">
            <AlertTriangle size={12} /> {violationCount}
          </div>
        )}
        {!isFullscreen && (
          <button onClick={onFullscreen} className="hidden rounded-lg p-1.5 text-foreground-muted transition-colors hover:bg-foreground/5 hover:text-foreground sm:block" title="Enter full screen" aria-label="Enter full screen">
            <Maximize size={15} />
          </button>
        )}
        <Button size="sm" icon={Send} onClick={onSubmit}>Submit</Button>
      </div>

      <div className="absolute inset-x-0 bottom-0 h-px bg-border">
        <div className={cn("h-full transition-[width] duration-1000 ease-linear", critical ? "bg-red-400" : warn ? "bg-amber-400" : "bg-accent")} style={{ width: `${pct}%` }} />
      </div>
    </header>
  );
}
