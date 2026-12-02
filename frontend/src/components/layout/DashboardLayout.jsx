import { useEffect, useRef, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  LayoutDashboard,
  FileQuestion,
  Menu,
  X,
  LogOut,
  Brain,
  BarChart3,
  Plus,
  Sun,
  Moon,
  ChevronsUpDown,
  LifeBuoy,
  Library,
  ShieldCheck,
  Building2,
  Search,
  Sparkles,
  Trophy,
  UserRound,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";
import Logo from "../ui/Logo";
import { cn } from "../../lib/cn";

const roleConfig = {
  albus: {
    label: "Platform admin",
    sections: [{ title: "Platform", items: [{ to: "/albus/dashboard", label: "Overview", icon: ShieldCheck }, { to: "/assistant", label: "AI assistant", icon: Sparkles }] }],
  },
  company: {
    label: "Workspace",
    cta: { to: "/company/assessments/create", label: "New assessment" },
    sections: [
      {
        title: "Workspace",
        items: [
          { to: "/company/dashboard", label: "Overview", icon: LayoutDashboard },
          { to: "/company/students", label: "Find students", icon: Search },
          { to: "/company/questions", label: "Question bank", icon: Library, match: ["/company/questions/create"] },
          { to: "/company/analytics", label: "Analytics", icon: BarChart3 },
          { to: "/company/ai-dashboard", label: "AI insights", icon: Brain },
          { to: "/assistant", label: "AI assistant", icon: Sparkles },
        ],
      },
      {
        title: "Create",
        items: [
          { to: "/company/questions/create", label: "New question", icon: FileQuestion, exact: true },
          { to: "/company/assessments/create", label: "New assessment", icon: Plus },
        ],
      },
    ],
  },
  student: {
    label: "Student",
    sections: [{
      title: "Student",
      items: [
        { to: "/student/dashboard", label: "Live exams", icon: LayoutDashboard },
        { to: "/student/results", label: "Results", icon: Trophy },
        { to: "/student/profile", label: "Profile", icon: UserRound },
        { to: "/assistant", label: "AI assistant", icon: Sparkles },
      ],
    }],
  },
};

const titles = {
  "/albus/dashboard": "Platform overview",
  "/company/dashboard": "Overview",
  "/company/ai-dashboard": "AI insights",
  "/company/analytics": "Analytics",
  "/company/questions": "Question bank",
  "/company/questions/create": "New question",
  "/company/assessments/create": "New assessment",
  "/student/dashboard": "Live exams",
  "/student/results": "Results",
  "/student/profile": "Profile",
  "/company/students": "Find students",
  "/assistant": "AI assistant",
};

function NavItem({ item, onNavigate }) {
  const { pathname } = useLocation();
  const Icon = item.icon;
  const active = item.exact ? pathname === item.to : pathname === item.to || (pathname.startsWith(item.to + "/") && !item.exact && !(item.match || []).includes(pathname)) ;
  return (
    <NavLink
      to={item.to}
      onClick={onNavigate}
      className={cn(
        "group relative flex items-center gap-2.5 rounded-lg px-2.5 py-[7px] text-[13px] font-medium transition-colors duration-150",
        active ? "text-foreground" : "text-foreground-muted hover:bg-foreground/[0.04] hover:text-foreground"
      )}
    >
      {active && (
        <motion.span
          layoutId="nav-active"
          className="absolute inset-0 rounded-lg border border-border bg-foreground/[0.06] shadow-inset"
          transition={{ type: "spring", stiffness: 500, damping: 40 }}
        />
      )}
      <Icon size={16} className={cn("relative transition-colors", active ? "text-accent" : "text-foreground-subtle group-hover:text-foreground-muted")} />
      <span className="relative">{item.label}</span>
    </NavLink>
  );
}

function UserMenu({ name, sub, initials, onLogout }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    const h = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);
  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center gap-2.5 rounded-xl p-2 text-left transition-colors hover:bg-foreground/[0.05]"
      >
        <span className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-accent-gradient text-[11px] font-semibold text-white shadow-glow">
          {initials}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13px] font-medium text-foreground">{name}</span>
          <span className="block truncate text-[11px] text-foreground-subtle">{sub}</span>
        </span>
        <ChevronsUpDown size={14} className="text-foreground-subtle" />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 6, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.97 }}
            transition={{ duration: 0.15 }}
            className="absolute bottom-full left-0 right-0 mb-2 overflow-hidden rounded-xl border border-border-strong bg-surface-raised p-1 shadow-elevated-lg"
          >
            <NavLink to="/report" className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-[13px] text-foreground-muted hover:bg-foreground/5 hover:text-foreground">
              <LifeBuoy size={14} /> Report an issue
            </NavLink>
            <button onClick={onLogout} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-[13px] text-red-400 hover:bg-red-500/10">
              <LogOut size={14} /> Sign out
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function Sidebar({ config, user, onNavigate, onLogout }) {
  const name = user?.company_name || user?.name || user?.student_name || user?.email || "User";
  const initials = name.split(/[\s@.]+/).filter(Boolean).map((s) => s[0]).join("").toUpperCase().slice(0, 2);
  return (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center px-4">
        <Logo to="/" size={26} />
        <span className="ml-2 rounded-md border border-border px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wider text-foreground-subtle">
          {config.label}
        </span>
      </div>
      {config.cta && (
        <div className="px-3 pb-2 pt-1">
          <NavLink
            to={config.cta.to}
            onClick={onNavigate}
            className="group flex h-9 items-center justify-center gap-2 rounded-lg border border-border-strong bg-foreground/[0.04] text-[13px] font-medium text-foreground transition-all hover:border-accent/50 hover:bg-accent/10"
          >
            <Plus size={15} className="transition-transform duration-300 group-hover:rotate-90" />
            {config.cta.label}
          </NavLink>
        </div>
      )}
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-3">
        {config.sections.map((s) => (
          <div key={s.title}>
            <p className="mb-1.5 px-2.5 text-[11px] font-medium uppercase tracking-[0.12em] text-foreground-subtle">{s.title}</p>
            <div className="space-y-0.5">
              {s.items.map((it) => (
                <NavItem key={it.to + it.label} item={it} onNavigate={onNavigate} />
              ))}
            </div>
          </div>
        ))}
      </nav>
      <div className="border-t border-border p-2">
        <UserMenu name={name} sub={user?.albus_id ? `ID ${user.albus_id}` : user?.email || config.label} initials={initials || "U"} onLogout={onLogout} />
      </div>
    </div>
  );
}

export default function DashboardLayout({ children, title, actions, fullWidth = false }) {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();
  const config = roleConfig[user?.role] || roleConfig.student;
  const pageTitle = title || titles[location.pathname] || "";

  useEffect(() => setOpen(false), [location.pathname]);

  return (
    <div className="min-h-screen bg-surface">
      <div className="pointer-events-none fixed inset-x-0 top-0 z-0 h-[420px] bg-[radial-gradient(ellipse_60%_80%_at_60%_-20%,rgb(var(--accent)/0.12),transparent)]" />

      <aside className="fixed inset-y-0 left-0 z-40 hidden w-[248px] border-r border-border bg-surface-raised/50 backdrop-blur-xl lg:block">
        <Sidebar config={config} user={user} onLogout={logout} />
      </aside>

      <AnimatePresence>
        {open && (
          <>
            <motion.div
              className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(false)}
            />
            <motion.aside
              className="fixed inset-y-0 left-0 z-50 w-[272px] border-r border-border bg-surface-raised lg:hidden"
              initial={{ x: -290 }}
              animate={{ x: 0 }}
              exit={{ x: -290 }}
              transition={{ type: "spring", stiffness: 380, damping: 36 }}
            >
              <button onClick={() => setOpen(false)} className="absolute right-3 top-3.5 rounded-lg p-1.5 text-foreground-muted hover:bg-foreground/5" aria-label="Close menu">
                <X size={18} />
              </button>
              <Sidebar config={config} user={user} onNavigate={() => setOpen(false)} onLogout={logout} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      <div className="relative z-10 lg:pl-[248px]">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-border bg-surface/70 px-4 backdrop-blur-xl sm:px-6">
          <button onClick={() => setOpen(true)} className="-ml-1 rounded-lg p-1.5 text-foreground-muted hover:bg-foreground/5 lg:hidden" aria-label="Open menu">
            <Menu size={18} />
          </button>
          <div className="flex min-w-0 items-center gap-2 text-[13px]">
            <span className="hidden text-foreground-subtle sm:inline">{config.label}</span>
            <span className="hidden text-foreground-subtle sm:inline">/</span>
            <span className="truncate font-medium text-foreground">{pageTitle}</span>
          </div>
          <div className="ml-auto flex items-center gap-1.5">
            {actions}
            {user?.role === "company" && (
              <button onClick={() => navigate("/company/dashboard")} className="hidden rounded-lg p-2 text-foreground-muted transition-colors hover:bg-foreground/5 hover:text-foreground sm:block" aria-label="Workspace">
                <Building2 size={16} />
              </button>
            )}
            <button
              onClick={toggleTheme}
              className="relative rounded-lg p-2 text-foreground-muted transition-colors hover:bg-foreground/5 hover:text-foreground"
              aria-label="Toggle theme"
            >
              <AnimatePresence mode="wait" initial={false}>
                <motion.span key={theme} initial={{ rotate: -90, opacity: 0 }} animate={{ rotate: 0, opacity: 1 }} exit={{ rotate: 90, opacity: 0 }} transition={{ duration: 0.2 }} className="block">
                  {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
                </motion.span>
              </AnimatePresence>
            </button>
          </div>
        </header>
        <main id="main-content" className={cn("px-4 py-8 sm:px-6 lg:px-10", !fullWidth && "mx-auto max-w-[1240px]")}>
          {children}
        </main>
      </div>
    </div>
  );
}
