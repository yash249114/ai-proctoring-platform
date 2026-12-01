import { motion } from "framer-motion";
import { ArrowLeft, CheckCircle2, Quote } from "lucide-react";
import { Link } from "react-router-dom";
import Logo from "../ui/Logo";
import { AuthScene } from "../three";

const defaultPoints = [
  "Real code execution with hidden test cases",
  "Live webcam and focus proctoring",
  "Instant, weighted scoring on submit",
];

export default function AuthLayout({ title, subtitle, children, footer, aside, points = defaultPoints, back = "/" }) {
  return (
    <div className="relative grid min-h-screen bg-surface lg:grid-cols-[1fr_1.05fr]">
      <div className="relative flex flex-col px-6 py-8 sm:px-12">
        <div className="flex items-center justify-between">
          <Logo />
          <Link to={back} className="group inline-flex items-center gap-1.5 text-[13px] text-foreground-muted transition-colors hover:text-foreground">
            <ArrowLeft size={14} className="transition-transform group-hover:-translate-x-0.5" /> Back
          </Link>
        </div>
        <div className="flex flex-1 items-center justify-center py-12">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
            className="w-full max-w-[400px]"
          >
            <h1 className="text-[28px] font-semibold tracking-tight text-foreground">{title}</h1>
            {subtitle && <p className="mt-2 text-sm text-foreground-muted">{subtitle}</p>}
            <div className="mt-8">{children}</div>
            {footer && <div className="mt-8 text-center text-[13px] text-foreground-muted">{footer}</div>}
          </motion.div>
        </div>
        <p className="text-center text-xs text-foreground-subtle">Protected by rate limiting and encrypted sessions.</p>
      </div>

      <div className="relative hidden overflow-hidden border-l border-border bg-surface-raised lg:block">
        <div className="absolute inset-0 bg-grid opacity-70 mask-radial" />
        <div className="absolute -right-40 -top-40 h-[520px] w-[520px] rounded-full bg-accent/25 blur-[120px]" />
        <div className="absolute -bottom-40 -left-20 h-[420px] w-[420px] rounded-full bg-sky-500/10 blur-[120px]" />
        <motion.div initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 1.4, ease: [0.16, 1, 0.3, 1] }} className="absolute inset-x-0 top-0 h-[62%]">
          <AuthScene className="h-full w-full" />
        </motion.div>
        <div className="relative flex h-full flex-col justify-between p-14">
          <div />
          {aside || (
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2, duration: 0.8, ease: [0.16, 1, 0.3, 1] }}>
              <Quote className="mb-6 text-accent" size={28} />
              <p className="max-w-md text-2xl font-medium leading-snug tracking-tight text-foreground">
                Every verdict is backed by a compiled run against real test cases. That is the difference between a screen and a guess.
              </p>
              <ul className="mt-10 space-y-3">
                {points.map((p, i) => (
                  <motion.li
                    key={p}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.4 + i * 0.1 }}
                    className="flex items-center gap-3 text-sm text-foreground-muted"
                  >
                    <CheckCircle2 size={16} className="text-accent" /> {p}
                  </motion.li>
                ))}
              </ul>
            </motion.div>
          )}
          <div className="flex items-center gap-3 text-xs text-foreground-subtle">
            <span className="h-px flex-1 bg-border" />
            Albus assessment platform
            <span className="h-px flex-1 bg-border" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function FormError({ children }) {
  if (!children) return null;
  return (
    <motion.div
      initial={{ opacity: 0, y: -4, height: 0 }}
      animate={{ opacity: 1, y: 0, height: "auto" }}
      className="rounded-xl border border-red-500/25 bg-red-500/[0.08] px-3.5 py-2.5 text-[13px] text-red-400"
      role="alert"
    >
      {children}
    </motion.div>
  );
}

export function FormSuccess({ children }) {
  if (!children) return null;
  return (
    <motion.div initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="rounded-xl border border-emerald-500/25 bg-emerald-500/[0.08] px-3.5 py-2.5 text-[13px] text-emerald-400">
      {children}
    </motion.div>
  );
}
