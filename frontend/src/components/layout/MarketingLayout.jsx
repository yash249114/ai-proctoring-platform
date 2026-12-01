import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Menu, Moon, Sun, X } from "lucide-react";
import Logo from "../ui/Logo";
import Button from "../ui/Button";
import { useTheme } from "../../context/ThemeContext";
import { useAuth } from "../../context/AuthContext";
import { cn } from "../../lib/cn";

const links = [
  { to: "/#product", label: "Product" },
  { to: "/#compiler", label: "Judge" },
  { to: "/#security", label: "Security" },
  { to: "/about", label: "Company" },
  { to: "/contact", label: "Contact" },
];

const homeFor = { albus: "/albus/dashboard", company: "/company/dashboard", student: "/student/dashboard" };

export function MarketingNav() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();
  const { pathname } = useLocation();

  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 8);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  useEffect(() => setOpen(false), [pathname]);

  return (
    <header className="fixed inset-x-0 top-0 z-50 px-4 pt-3">
      <div
        className={cn(
          "mx-auto flex h-14 max-w-6xl items-center gap-6 rounded-2xl px-4 transition-all duration-500 ease-out-expo",
          scrolled ? "border border-border bg-surface/70 shadow-elevated-lg backdrop-blur-xl" : "border border-transparent"
        )}
      >
        <Logo />
        <nav className="hidden items-center gap-1 md:flex">
          {links.map((l) => (
            <a
              key={l.to}
              href={l.to}
              className="rounded-lg px-3 py-1.5 text-[13px] font-medium text-foreground-muted transition-colors hover:bg-foreground/[0.04] hover:text-foreground"
            >
              {l.label}
            </a>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <button onClick={toggleTheme} className="rounded-lg p-2 text-foreground-muted transition-colors hover:bg-foreground/5 hover:text-foreground" aria-label="Toggle theme">
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          {user ? (
            <Button to={homeFor[user.role] || "/login"} size="sm" iconRight={ArrowRight}>Dashboard</Button>
          ) : (
            <>
              <Link to="/login" className="hidden rounded-lg px-3 py-1.5 text-[13px] font-medium text-foreground-muted transition-colors hover:text-foreground sm:block">
                Sign in
              </Link>
              <Button to="/company/register" size="sm" variant="white" className="hidden sm:inline-flex">Get started</Button>
            </>
          )}
          <button onClick={() => setOpen((o) => !o)} className="rounded-lg p-2 text-foreground-muted md:hidden" aria-label="Menu">
            {open ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="mx-auto mt-2 max-w-6xl rounded-2xl border border-border bg-surface-raised/95 p-2 shadow-elevated-lg backdrop-blur-xl md:hidden"
          >
            {links.map((l) => (
              <a key={l.to} href={l.to} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2.5 text-sm text-foreground-muted hover:bg-foreground/5 hover:text-foreground">
                {l.label}
              </a>
            ))}
            <div className="mt-2 grid grid-cols-2 gap-2 border-t border-border pt-2">
              <Button to="/login" variant="secondary" size="sm">Sign in</Button>
              <Button to="/company/register" size="sm">Get started</Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}

const footerCols = [
  { title: "Product", links: [["Proctoring", "/#security"], ["Code judge", "/#compiler"], ["Analytics", "/#product"], ["Pricing", "/contact"]] },
  { title: "Company", links: [["About", "/about"], ["Contact", "/contact"], ["Report an issue", "/report"]] },
  { title: "Access", links: [["Company sign in", "/company/login"], ["Candidate sign in", "/student/login"], ["Create workspace", "/company/register"]] },
];

export function MarketingFooter() {
  return (
    <footer className="relative border-t border-border">
      <div className="mx-auto grid max-w-6xl gap-10 px-6 py-16 md:grid-cols-[1.4fr_repeat(3,1fr)]">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm leading-relaxed text-foreground-muted">
            The assessment platform for teams that hire engineers seriously. Real code execution, live proctoring, instant scoring.
          </p>
          <div className="mt-6 inline-flex items-center gap-2 rounded-full border border-border px-3 py-1 text-xs text-foreground-muted">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400" />
            </span>
            Sandboxed judge · 5 languages
          </div>
        </div>
        {footerCols.map((c) => (
          <div key={c.title}>
            <p className="text-[13px] font-medium text-foreground">{c.title}</p>
            <ul className="mt-4 space-y-2.5">
              {c.links.map(([label, to]) => (
                <li key={label}>
                  <a href={to} className="text-[13px] text-foreground-muted transition-colors hover:text-foreground">{label}</a>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-6 py-6 text-xs text-foreground-subtle sm:flex-row">
          <span>© {new Date().getFullYear()} Albus, Inc. All rights reserved.</span>
          <span className="flex gap-5">
            <a href="/about" className="hover:text-foreground">Privacy</a>
            <a href="/about" className="hover:text-foreground">Terms</a>
            <a href="/#security" className="hover:text-foreground">Security</a>
          </span>
        </div>
      </div>
    </footer>
  );
}

export default function MarketingLayout({ children }) {
  const { hash, pathname } = useLocation();
  useEffect(() => {
    if (hash) {
      const el = document.getElementById(hash.slice(1));
      if (el) setTimeout(() => el.scrollIntoView({ behavior: "smooth" }), 50);
    } else window.scrollTo(0, 0);
  }, [hash, pathname]);
  return (
    <div className="relative min-h-screen overflow-x-clip bg-surface">
      <MarketingNav />
      <main id="main-content">{children}</main>
      <MarketingFooter />
    </div>
  );
}
