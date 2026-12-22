import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUp, Bot, Copy, Plus, Sparkles, Square, User } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import { showToast } from "../components/ui/Toast";
import { useAuth } from "../context/AuthContext";
import useApi from "../hooks/useApi";
import session from "../lib/session";
import { cn } from "../lib/cn";

const BASE = import.meta.env.VITE_API_URL || "/api/v1";

const PROMPTS = {
  student: ["Explain dynamic programming with a simple example", "How do I approach a two-pointer problem?", "Quiz me on SQL joins", "Tips to stay calm in a timed coding test"],
  company: ["Write a medium coding question on hash maps with test cases", "Draft a rubric for a backend engineer assessment", "Suggest 5 MCQs on operating systems", "Write a job description for a React intern"],
  albus: ["Summarise best practices for exam proctoring", "Draft a platform status update"],
};

function Message({ m }) {
  const parts = m.content.split(/```(\w*)\n?([\s\S]*?)(?:```|$)/g);
  const out = [];
  for (let i = 0; i < parts.length; i += 3) {
    if (parts[i]) out.push(<p key={i} className="whitespace-pre-wrap">{parts[i]}</p>);
    if (parts[i + 2] != null) out.push(
      <div key={i + "c"} className="group relative my-2 overflow-hidden rounded-xl border border-border bg-surface-sunken">
        <div className="flex items-center justify-between border-b border-border px-3 py-1.5 text-[11px] text-foreground-subtle">
          <span>{parts[i + 1] || "code"}</span>
          <button onClick={() => { navigator.clipboard?.writeText(parts[i + 2]); showToast("Copied", "success"); }} className="inline-flex items-center gap-1 hover:text-foreground"><Copy size={11} /> Copy</button>
        </div>
        <pre className="overflow-x-auto p-3 font-mono text-[12.5px] leading-relaxed"><code>{parts[i + 2]}</code></pre>
      </div>
    );
  }
  const mine = m.role === "user";
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className={cn("flex gap-3", mine && "flex-row-reverse")}>
      <div className={cn("flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg", mine ? "bg-foreground/[0.08] text-foreground-muted" : "bg-accent-gradient text-white shadow-glow")}>
        {mine ? <User size={15} /> : <Bot size={15} />}
      </div>
      <div className={cn("max-w-[80%] space-y-1 rounded-2xl px-4 py-3 text-sm leading-relaxed", mine ? "bg-accent/15 text-foreground" : "border border-border bg-surface-raised text-foreground", m.error && "border-red-500/30 text-red-400")}>
        {out.length ? out : <span className="inline-flex gap-1">{[0, 1, 2].map((d) => <span key={d} className="h-1.5 w-1.5 animate-bounce rounded-full bg-foreground-subtle" style={{ animationDelay: `${d * 120}ms` }} />)}</span>}
        {m.model && <p className="pt-1 text-[10px] uppercase tracking-wider text-foreground-subtle">{m.model}</p>}
      </div>
    </motion.div>
  );
}

export default function Assistant() {
  const { user } = useAuth();
  const { data } = useApi("/ai/models");
  const models = data?.models || [];
  const [model, setModel] = useState(() => { try { return localStorage.getItem("albus_chat_model") || ""; } catch { return ""; } });
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const abort = useRef(null);
  const end = useRef(null);
  const active = models.find((m) => m.id === model) || models[0];

  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages]);
  useEffect(() => { if (active) try { localStorage.setItem("albus_chat_model", active.id); } catch { /* ignore */ } }, [active]);

  const send = async (text) => {
    const content = (text ?? input).trim();
    if (!content || busy || !active) return;
    setInput("");
    const history = [...messages.filter((m) => !m.error), { role: "user", content }];
    setMessages([...history, { role: "assistant", content: "", model: active.name }]);
    setBusy(true);
    const ctrl = new AbortController();
    abort.current = ctrl;
    const patch = (fn) => setMessages((ms) => { const c = [...ms]; c[c.length - 1] = fn(c[c.length - 1]); return c; });
    try {
      const res = await fetch(`${BASE}/ai/chat`, {
        method: "POST", signal: ctrl.signal,
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.get("token")}` },
        body: JSON.stringify({ model: active.id, messages: history.map(({ role, content: c }) => ({ role, content: c })) }),
      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        throw new Error(j?.error?.message || j?.detail || "The assistant is unavailable");
      }
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split("\n\n");
        buf = lines.pop();
        for (const l of lines) {
          const d = l.replace(/^data: /, "").trim();
          if (!d || d === "[DONE]") continue;
          const j = JSON.parse(d);
          if (j.error) throw new Error(j.error);
          if (j.delta) patch((m) => ({ ...m, content: m.content + j.delta }));
        }
      }
    } catch (e) {
      if (e.name !== "AbortError") patch((m) => ({ ...m, content: m.content || e.message, error: !m.content }));
    } finally {
      setBusy(false);
      abort.current = null;
    }
  };

  const suggestions = PROMPTS[user?.role] || PROMPTS.student;

  return (
    <DashboardLayout title="AI assistant">
      <div className="mx-auto flex h-[calc(100vh-8.5rem)] max-w-3xl flex-col">
        <div className="mb-4 flex flex-wrap items-center gap-2">
          {models.map((m) => (
            <button key={m.id} onClick={() => setModel(m.id)}
              className={cn("rounded-full border px-3 py-1.5 text-xs transition-all", active?.id === m.id ? "border-accent bg-accent/15 text-foreground" : "border-border text-foreground-muted hover:border-border-strong hover:text-foreground")}>
              {m.name}<span className="ml-1.5 text-foreground-subtle">{m.provider}</span>
            </button>
          ))}
          {messages.length > 0 && (
            <button onClick={() => { abort.current?.abort(); setMessages([]); }} className="ml-auto inline-flex items-center gap-1 text-xs text-foreground-muted hover:text-foreground"><Plus size={13} /> New chat</button>
          )}
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto pb-4 pr-1">
          <AnimatePresence>
            {messages.length === 0 && (
              <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="flex h-full flex-col items-center justify-center text-center">
                <div className="relative mb-5"><div className="absolute inset-0 rounded-2xl bg-accent/30 blur-xl" /><div className="relative flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-gradient text-white"><Sparkles size={24} /></div></div>
                <h2 className="text-xl font-semibold tracking-tight text-foreground">How can I help?</h2>
                <p className="mt-1 text-sm text-foreground-muted">{data && !data.enabled ? "The assistant isn't configured on the server yet." : "Pick a model above and ask anything."}</p>
                <div className="mt-6 grid w-full gap-2 sm:grid-cols-2">
                  {suggestions.map((s) => (
                    <button key={s} onClick={() => send(s)} className="rounded-xl border border-border bg-surface-raised/60 p-3 text-left text-[13px] text-foreground-muted transition-all hover:border-accent/40 hover:text-foreground">{s}</button>
                  ))}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
          {messages.map((m, i) => <Message key={i} m={m} />)}
          <div ref={end} />
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="relative">
          <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={1}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            placeholder={active ? `Message ${active.name}…` : "Loading models…"} aria-label="Message"
            className="input-field max-h-40 min-h-[56px] w-full resize-none rounded-2xl py-4 pl-4 pr-14 text-sm" />
          {busy ? (
            <button type="button" onClick={() => abort.current?.abort()} className="absolute bottom-3 right-3 flex h-8 w-8 items-center justify-center rounded-lg bg-foreground/10 text-foreground" aria-label="Stop"><Square size={13} /></button>
          ) : (
            <button type="submit" disabled={!input.trim() || !active} className="absolute bottom-3 right-3 flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-white transition-opacity disabled:opacity-30" aria-label="Send"><ArrowUp size={15} /></button>
          )}
        </form>
      </div>
    </DashboardLayout>
  );
}
