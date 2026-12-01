import { cn } from "../../lib/cn";
import { BadgeScene } from "../three";

export default function PageHeader({ title, description, actions, eyebrow, className, scene }) {
  if (scene) {
    return (
      <div className={cn("card relative mb-8 overflow-hidden p-6 animate-slide-up sm:p-8", className)}>
        <div className="pointer-events-none absolute inset-0 bg-grid opacity-50 mask-radial" />
        <div className="pointer-events-none absolute -right-10 -top-24 h-72 w-96 rounded-full bg-accent/20 blur-[90px]" />
        <BadgeScene kind={scene} className="pointer-events-none absolute -right-6 top-1/2 hidden h-[260px] w-[340px] -translate-y-1/2 md:block" />
        <div className="relative max-w-xl">
          {eyebrow && <div className="mb-2 text-xs font-medium uppercase tracking-[0.14em] text-accent">{eyebrow}</div>}
          <h1 className="text-2xl font-semibold tracking-tight text-foreground sm:text-[30px]">{title}</h1>
          {description && <p className="mt-1.5 text-sm text-foreground-muted">{description}</p>}
          {actions && <div className="mt-6 flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      </div>
    );
  }
  return (
    <div className={cn("mb-8 flex flex-col gap-4 animate-slide-up sm:flex-row sm:items-end sm:justify-between", className)}>
      <div className="min-w-0">
        {eyebrow && <div className="mb-2 text-xs font-medium uppercase tracking-[0.14em] text-accent">{eyebrow}</div>}
        <h1 className="text-2xl font-semibold tracking-tight text-foreground sm:text-[28px]">{title}</h1>
        {description && <p className="mt-1.5 max-w-2xl text-sm text-foreground-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}
