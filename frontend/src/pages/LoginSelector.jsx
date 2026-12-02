import { motion } from "framer-motion";
import { ArrowRight, Building2, GraduationCap, ShieldCheck } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/ui/Logo";
import useSpotlight from "../hooks/useSpotlight";

const options = [
  { icon: Building2, title: "Company", desc: "Create assessments, manage candidates and review scored results.", path: "/company/login", cta: "Sign in as company", tone: "from-violet-500/20" },
  { icon: GraduationCap, title: "Student", desc: "Your Albus ID, live exams, results and profile in one place.", path: "/student/login", cta: "Sign in as student", tone: "from-sky-500/20" },
  { icon: ShieldCheck, title: "Platform admin", desc: "Verify workspaces and monitor platform health.", path: "/albus/login", cta: "Admin sign in", tone: "from-emerald-500/20" },
];

function Option({ o, i }) {
  const onMove = useSpotlight();
  const navigate = useNavigate();
  return (
    <motion.button
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.15 + i * 0.08, duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
      onMouseMove={onMove}
      onClick={() => navigate(o.path)}
      className="card spotlight card-interactive group relative flex flex-col overflow-hidden p-6 text-left"
    >
      <div className={`pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-gradient-to-br ${o.tone} to-transparent blur-2xl transition-opacity duration-500 group-hover:opacity-100 opacity-60`} />
      <div className="relative mb-10 flex h-11 w-11 items-center justify-center rounded-xl border border-border bg-surface-overlay text-foreground transition-all duration-500 group-hover:scale-110 group-hover:text-accent">
        <o.icon size={20} />
      </div>
      <h2 className="relative text-lg font-semibold text-foreground">{o.title}</h2>
      <p className="relative mt-1.5 text-sm leading-relaxed text-foreground-muted">{o.desc}</p>
      <span className="relative mt-6 inline-flex items-center gap-1.5 text-[13px] font-medium text-foreground">
        {o.cta}
        <ArrowRight size={14} className="transition-transform duration-300 group-hover:translate-x-1" />
      </span>
    </motion.button>
  );
}

export default function LoginSelector() {
  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-surface">
      <div className="pointer-events-none absolute inset-0 bg-grid mask-radial opacity-60" />
      <div className="pointer-events-none absolute left-1/2 top-0 h-[500px] w-[900px] -translate-x-1/2 bg-[radial-gradient(ellipse_at_top,rgb(var(--accent)/0.2),transparent_60%)]" />
      <div className="relative flex items-center justify-between px-6 py-6 sm:px-10">
        <Logo />
        <Link to="/" className="text-[13px] text-foreground-muted transition-colors hover:text-foreground">Back to site</Link>
      </div>
      <div className="relative flex flex-1 items-center justify-center px-6 pb-20">
        <div className="w-full max-w-4xl">
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="mb-10 text-center">
            <h1 className="text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">Sign in to Albus</h1>
            <p className="mt-3 text-foreground-muted">Choose how you&apos;re using Albus today.</p>
          </motion.div>
          <div className="grid gap-4 md:grid-cols-3">
            {options.map((o, i) => <Option key={o.title} o={o} i={i} />)}
          </div>
          <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }} className="mt-10 text-center text-[13px] text-foreground-muted">
            New here? <Link to="/student/register" className="font-medium text-foreground underline-offset-4 hover:underline">Create a student account</Link>
            {" "}or{" "}<Link to="/company/register" className="font-medium text-foreground underline-offset-4 hover:underline">register your company</Link>
          </motion.p>
        </div>
      </div>
    </div>
  );
}
