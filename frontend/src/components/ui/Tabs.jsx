import { motion } from "framer-motion";
import { useId } from "react";
import { cn } from "../../lib/cn";

/** Segmented tabs with an animated pill. items: [{ value, label, icon?, count? }] */
export default function Tabs({ items, value, onChange, className, size = "md" }) {
  const id = useId();
  return (
    <div role="tablist" className={cn("inline-flex items-center gap-0.5 rounded-xl border border-border bg-surface-sunken/60 p-1", className)}>
      {items.map((it) => {
        const active = it.value === value;
        const Icon = it.icon;
        return (
          <button
            key={it.value}
            role="tab"
            aria-selected={active}
            onClick={() => onChange(it.value)}
            className={cn(
              "relative inline-flex items-center gap-1.5 rounded-lg font-medium transition-colors",
              size === "sm" ? "px-2.5 py-1 text-xs" : "px-3 py-1.5 text-[13px]",
              active ? "text-foreground" : "text-foreground-muted hover:text-foreground"
            )}
          >
            {active && (
              <motion.span
                layoutId={`tab-${id}`}
                className="absolute inset-0 rounded-lg border border-border-strong bg-surface-raised shadow-elevated"
                transition={{ type: "spring", stiffness: 500, damping: 38 }}
              />
            )}
            <span className="relative flex items-center gap-1.5">
              {Icon && <Icon size={14} />}
              {it.label}
              {it.count != null && (
                <span className={cn("rounded-full px-1.5 font-mono text-[10px]", active ? "bg-accent/15 text-accent" : "bg-foreground/5")}>{it.count}</span>
              )}
            </span>
          </button>
        );
      })}
    </div>
  );
}
