import { forwardRef } from "react";
import { Link } from "react-router-dom";
import Spinner from "./Spinner";
import { cn } from "../../lib/cn";

const variants = {
  primary: "bg-accent text-accent-foreground hover:bg-accent-hover",
  secondary:
    "bg-surface-raised text-foreground border border-border-strong hover:bg-surface-overlay",
  outline: "border border-border-strong text-foreground hover:bg-foreground/5",
  ghost: "text-foreground-muted hover:text-foreground hover:bg-foreground/[0.06]",
  danger: "bg-danger text-white hover:brightness-95",
  success: "bg-success text-white hover:brightness-95",
  white: "bg-foreground text-surface hover:bg-foreground/90 ",
};

const sizes = {
  xs: "h-7 px-2.5 text-xs gap-1.5 rounded-lg",
  sm: "h-8 px-3 text-[13px] gap-1.5 rounded-lg",
  md: "h-10 px-4 text-sm gap-2 rounded-lg",
  lg: "h-12 px-6 text-[15px] gap-2.5 rounded-lg",
  icon: "h-9 w-9 rounded-lg",
  "icon-sm": "h-8 w-8 rounded-lg",
};

const Button = forwardRef(function Button(
  { as, to, href, variant = "primary", size = "md", loading = false, disabled, icon: Icon, iconRight: IconRight, className, children, ...props },
  ref
) {
  const cls = cn(
    "group/btn relative inline-flex select-none items-center justify-center whitespace-nowrap font-medium",
    "transition-colors duration-150 active:translate-y-px",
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
        <IconRight size={iconSize} className="" />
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
