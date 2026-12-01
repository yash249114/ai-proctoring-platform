import { forwardRef } from "react";
import { Link } from "react-router-dom";
import Spinner from "./Spinner";
import { cn } from "../../lib/cn";

const variants = {
  primary:
    "text-white bg-[linear-gradient(180deg,rgb(var(--accent-hover)),rgb(var(--accent)))] shadow-[0_0_0_1px_rgb(var(--accent)/0.6),0_8px_24px_-8px_rgb(var(--accent)/0.7),inset_0_1px_0_rgb(255_255_255/0.22)] hover:brightness-110 hover:shadow-[0_0_0_1px_rgb(var(--accent)/0.8),0_12px_32px_-8px_rgb(var(--accent)/0.85),inset_0_1px_0_rgb(255_255_255/0.25)]",
  secondary:
    "bg-surface-raised text-foreground border border-border shadow-elevated hover:bg-surface-overlay hover:border-border-strong",
  outline: "border border-border-strong text-foreground hover:bg-foreground/5",
  ghost: "text-foreground-muted hover:text-foreground hover:bg-foreground/[0.06]",
  danger:
    "text-white bg-[linear-gradient(180deg,#f87171,#dc2626)] shadow-[0_0_0_1px_rgb(220_38_38/0.6),0_8px_24px_-8px_rgb(220_38_38/0.6),inset_0_1px_0_rgb(255_255_255/0.2)] hover:brightness-110",
  success:
    "text-white bg-[linear-gradient(180deg,#34d399,#059669)] shadow-[0_0_0_1px_rgb(5_150_105/0.6),0_8px_24px_-8px_rgb(5_150_105/0.6),inset_0_1px_0_rgb(255_255_255/0.2)] hover:brightness-110",
  white: "bg-foreground text-surface hover:bg-foreground/90 shadow-elevated",
};

const sizes = {
  xs: "h-7 px-2.5 text-xs gap-1.5 rounded-lg",
  sm: "h-8 px-3 text-[13px] gap-1.5 rounded-lg",
  md: "h-10 px-4 text-sm gap-2 rounded-xl",
  lg: "h-12 px-6 text-[15px] gap-2.5 rounded-xl",
  icon: "h-9 w-9 rounded-lg",
  "icon-sm": "h-8 w-8 rounded-lg",
};

const Button = forwardRef(function Button(
  { as, to, href, variant = "primary", size = "md", loading = false, disabled, icon: Icon, iconRight: IconRight, className, children, ...props },
  ref
) {
  const cls = cn(
    "group/btn relative inline-flex select-none items-center justify-center whitespace-nowrap font-medium",
    "transition-all duration-200 ease-out-expo active:scale-[0.97]",
    "disabled:pointer-events-none disabled:opacity-50",
    variants[variant],
    sizes[size],
    className
  );
  const iconSize = size === "lg" ? 18 : size === "xs" || size === "sm" ? 14 : 16;
  const content = (
    <>
      {loading ? <Spinner size={iconSize} /> : Icon ? <Icon size={iconSize} strokeWidth={2} /> : null}
      {children}
      {IconRight && !loading && (
        <IconRight size={iconSize} className="transition-transform duration-200 group-hover/btn:translate-x-0.5" />
      )}
    </>
  );
  if (to) return <Link ref={ref} to={to} className={cls} {...props}>{content}</Link>;
  if (href) return <a ref={ref} href={href} className={cls} {...props}>{content}</a>;
  const Comp = as || "button";
  return (
    <Comp ref={ref} className={cls} disabled={disabled || loading} aria-busy={loading || undefined} {...props}>
      {content}
    </Comp>
  );
});

export default Button;
