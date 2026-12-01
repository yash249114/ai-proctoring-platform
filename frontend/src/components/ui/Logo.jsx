import { Link } from "react-router-dom";
import { cn } from "../../lib/cn";

export function LogoMark({ size = 28, className }) {
  return (
    <span className={cn("relative inline-flex items-center justify-center", className)} style={{ width: size, height: size }}>
      <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
        <defs>
          <linearGradient id="albus-g" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="rgb(var(--accent-hover))" />
            <stop offset="1" stopColor="rgb(var(--accent-2))" />
          </linearGradient>
        </defs>
        <rect x="1" y="1" width="30" height="30" rx="9" fill="url(#albus-g)" />
        <path d="M16 7.5 24 24h-3.6l-1.6-3.5h-5.6L11.6 24H8l8-16.5Zm0 6.6-1.9 4.1h3.8L16 14.1Z" fill="white" />
        <rect x="1.5" y="1.5" width="29" height="29" rx="8.5" fill="none" stroke="white" strokeOpacity=".25" />
      </svg>
    </span>
  );
}

export default function Logo({ to = "/", size = 28, className, showText = true }) {
  return (
    <Link to={to} className={cn("group inline-flex items-center gap-2.5", className)} aria-label="Albus home">
      <LogoMark size={size} className="transition-transform duration-500 ease-out-expo group-hover:rotate-[-8deg] group-hover:scale-105" />
      {showText && <span className="text-[17px] font-semibold tracking-tight text-foreground">Albus</span>}
    </Link>
  );
}
