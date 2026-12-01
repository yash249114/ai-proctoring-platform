import { cn } from "../../lib/cn";

export default function EmptyState({ icon, title, description, action, compact, className }) {
  const isComponent = typeof icon === "function" || (icon && typeof icon === "object" && icon.$$typeof && !icon.props);
  const Icon = isComponent ? icon : null;
  return (
    <div className={cn("flex flex-col items-center justify-center text-center", compact ? "py-8" : "py-16", className)}>
      {icon && (
        <div className="relative mb-5">
          <div className="absolute inset-0 rounded-2xl bg-accent/20 blur-xl" />
          <div className="relative flex h-14 w-14 items-center justify-center rounded-2xl border border-border bg-surface-raised text-2xl text-foreground-muted shadow-elevated">
            {Icon ? <Icon size={22} /> : icon}
          </div>
        </div>
      )}
      <h3 className="text-base font-semibold text-foreground">{title}</h3>
      {description && <p className="mt-1.5 max-w-sm text-sm text-foreground-muted">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
