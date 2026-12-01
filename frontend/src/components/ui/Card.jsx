import useSpotlight from "../../hooks/useSpotlight";
import { cn } from "../../lib/cn";

export default function Card({ as: Comp = "div", className, children, interactive = false, spotlight = false, padded = true, ...props }) {
  const onMove = useSpotlight();
  return (
    <Comp
      onMouseMove={spotlight ? onMove : undefined}
      className={cn("card", padded && "p-5", interactive && "card-interactive cursor-pointer", spotlight && "spotlight", className)}
      {...props}
    >
      {children}
    </Comp>
  );
}

export function CardHeader({ title, description, action, icon: Icon, className }) {
  return (
    <div className={cn("flex items-start justify-between gap-4", className)}>
      <div className="flex min-w-0 items-start gap-3">
        {Icon && (
          <div className="mt-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg border border-border bg-surface-overlay text-foreground-muted">
            <Icon size={15} />
          </div>
        )}
        <div className="min-w-0">
          <h3 className="text-[15px] font-semibold text-foreground">{title}</h3>
          {description && <p className="mt-0.5 text-[13px] text-foreground-muted">{description}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}
