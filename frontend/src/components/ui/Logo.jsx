import { Link } from "react-router-dom";
import { cn } from "../../lib/cn";

export function LogoMark({ size = 28, className }) {
  return (
    <span
      className={cn("inline-flex items-center justify-center rounded-md bg-foreground font-display font-bold text-surface", className)}
      style={{ width: size, height: size, fontSize: size * 0.62 }}
      aria-hidden="true"
    >
      A
    </span>
  );
}

export default function Logo({ to = "/", size = 28, className, showText = true }) {
  return (
    <Link to={to} className={cn("inline-flex items-center gap-2", className)} aria-label="Albus home">
      <LogoMark size={size} />
      {showText && <span className="font-display text-lg font-semibold text-foreground">Albus</span>}
    </Link>
  );
}
