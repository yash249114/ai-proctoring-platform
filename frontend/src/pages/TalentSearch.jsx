import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Fingerprint, GraduationCap, Search, Users } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card from "../components/ui/Card";
import EmptyState from "../components/ui/EmptyState";
import Spinner from "../components/ui/Spinner";
import useDebounce from "../hooks/useDebounce";
import api from "../api/axios";
import { cn, errMsg } from "../lib/cn";

function Highlight({ text, term }) {
  if (!term || !text?.toLowerCase().startsWith(term.toLowerCase())) return <>{text}</>;
  return <><span className="text-accent">{text.slice(0, term.length)}</span>{text.slice(term.length)}</>;
}

export default function TalentSearch() {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const term = useDebounce(q.trim(), 200);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef(null);

  useEffect(() => {
    if (!term) { setResults([]); return; }
    let alive = true;
    setLoading(true);
    setError("");
    api.get("/company/students/search", { params: { q: term } })
      .then((r) => alive && (setResults(r.data.results), setActive(0)))
      .catch((e) => alive && (setResults([]), setError(errMsg(e, "Search failed. Try again."))))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [term]);

  const open = (r) => navigate(`/company/students/${r.albus_id}`);
  const onKey = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, results.length - 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    if (e.key === "Enter" && results[active]) open(results[active]);
  };

  return (
    <DashboardLayout>
      <PageHeader scene="orb" eyebrow="Talent" title="Find students" description="Search by Albus ID or name. Open a profile to send an assessment link." />
      <div className="relative mx-auto max-w-2xl">
        <div className="relative">
          <Search size={18} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-foreground-subtle" />
          <input ref={inputRef} autoFocus value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKey}
            placeholder="Type an Albus ID, e.g. a7k2…" aria-label="Search students"
            className="input-field h-14 w-full rounded-2xl pl-12 pr-12 font-mono text-[15px]" />
          {loading && <Spinner className="absolute right-4 top-1/2 -translate-y-1/2" size={16} />}
        </div>
        <AnimatePresence>
          {term && (
            <motion.div initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
              className="mt-2 overflow-hidden rounded-2xl border border-border-strong bg-surface-raised shadow-elevated-lg">
              {error ? (
                <EmptyState compact icon={Users} title="Search didn't work" description={error} />
              ) : results.length === 0 && !loading ? (
                <EmptyState compact icon={Users} title="No matching students" description="Check the ID with the student. IDs are 10 characters, letters and numbers." />
              ) : results.map((r, i) => (
                <button key={r.albus_id} onMouseEnter={() => setActive(i)} onClick={() => open(r)}
                  className={cn("flex w-full items-center gap-4 px-4 py-3 text-left transition-colors", i === active ? "bg-accent/10" : "hover:bg-foreground/[0.03]")}>
                  <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-accent-gradient text-sm font-semibold text-white">
                    {r.name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-foreground">{r.name}</p>
                    <p className="mt-0.5 flex items-center gap-3 text-xs text-foreground-subtle">
                      <span className="inline-flex items-center gap-1 font-mono"><Fingerprint size={11} /><Highlight text={r.albus_id} term={term.toLowerCase()} /></span>
                      {r.college && <span className="inline-flex items-center gap-1 truncate"><GraduationCap size={11} />{r.college}</span>}
                    </p>
                  </div>
                  <ArrowRight size={15} className="text-foreground-subtle" />
                </button>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
        {!term && (
          <Card className="mt-8 text-center text-sm text-foreground-muted">
            Every student on Albus has a permanent 10-character ID. Ask candidates for theirs, or search by name.
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
}
