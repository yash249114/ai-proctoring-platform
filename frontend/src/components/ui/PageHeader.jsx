import { cn } from "../../lib/cn";
import { Spot } from "../art/Art";

export default function PageHeader({ title, description, actions, eyebrow, className, scene }) {
  return (
    <div className={cn("mb-8 flex flex-col gap-4 animate-slide-up sm:flex-row sm:items-end sm:justify-between", scene && "rounded-lg border border-border bg-surface-raised p-6", className)}>
      <div className="min-w-0">
        {eyebrow && <div className="mb-2 text-xs font-medium uppercase tracking-wider text-accent-2">{eyebrow}</div>}
        <h1 className="text-2xl text-foreground sm:text-[28px]">{title}</h1>
        {description && <p className="mt-1.5 max-w-2xl text-sm text-foreground-muted">{description}</p>}
      </div>
      {scene && <Spot className="hidden h-24 w-48 flex-shrink-0 md:block" />}
      {actions && <div className="flex flex-shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}
