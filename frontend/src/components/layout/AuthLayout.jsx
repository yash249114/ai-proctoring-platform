import { motion } from "framer-motion";
import { ArrowLeft } from "lucide-react";
import { Link } from "react-router-dom";
import Logo from "../ui/Logo";

const defaultPoints = [
  "Code runs in a sandbox: 5 seconds, 256 MB, no network.",
  "Webcam and tab switches are logged during the exam.",
  "Scores appear as soon as the candidate submits.",
];

export default function AuthLayout({ title, subtitle, children, footer, aside, points = defaultPoints, back = "/" }) {
  return (
    <div className="relative grid min-h-screen bg-surface lg:grid-cols-[1fr_1.05fr]">
      <div className="relative flex flex-col px-6 py-8 sm:px-12">
        <div className="flex items-center justify-between">
          <Logo />
          <Link to={back} className="group inline-flex items-center gap-1.5 text-[13px] text-foreground-muted transition-colors hover:text-foreground">
            <ArrowLeft size={14} /> Back
          </Link>
        </div>
        <div className="flex flex-1 items-center justify-center py-12">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
            className="w-full max-w-[400px]"
          >
            <h1 className="text-[28px] text-foreground">{title}</h1>
            {subtitle && <p className="mt-2 text-sm text-foreground-muted">{subtitle}</p>}
            <div className="mt-8">{children}</div>
            {footer && <div className="mt-8 text-center text-[13px] text-foreground-muted">{footer}</div>}
          </motion.div>
        </div>
        <p className="text-center text-xs text-foreground-subtle">Company and admin accounts need an authenticator app.</p>
      </div>

      <div className="hidden border-l border-border bg-surface-overlay/60 lg:block">
        <div className="flex h-full flex-col justify-center p-14">
          {aside || (
            <div className="max-w-md">
              <p className="font-display text-2xl leading-snug text-foreground">
                Hidden test cases run on submit, so a green sample run doesn&apos;t guarantee a pass.
              </p>
              <ul className="mt-8 space-y-2 text-sm text-foreground-muted">
                {points.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </div>
          )}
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
      className="rounded-lg border border-danger/30 bg-danger-muted px-3.5 py-2.5 text-[13px] text-danger"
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
