import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, CheckCircle2, AlertCircle, AlertTriangle, Info } from "lucide-react";

const variants = {
  success: { icon: CheckCircle2, color: "text-emerald-400", bar: "bg-emerald-400" },
  error: { icon: AlertCircle, color: "text-red-400", bar: "bg-red-400" },
  warning: { icon: AlertTriangle, color: "text-amber-400", bar: "bg-amber-400" },
  info: { icon: Info, color: "text-sky-400", bar: "bg-sky-400" },
};

let toastId = 0;
const listeners = new Set();

export function showToast(message, variant = "info", duration = 4200) {
  const id = ++toastId;
  listeners.forEach((fn) => fn({ id, message, variant, duration }));
  return id;
}

function ToastItem({ t, onClose }) {
  const { icon: Icon, color, bar } = variants[t.variant] || variants.info;
  useEffect(() => {
    const timer = setTimeout(onClose, t.duration);
    return () => clearTimeout(timer);
  }, [t.duration, onClose]);
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: -12, scale: 0.96 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, x: 40, scale: 0.96 }}
      transition={{ type: "spring", stiffness: 420, damping: 32 }}
      className="pointer-events-auto relative flex w-[360px] max-w-[calc(100vw-2rem)] items-start gap-3 overflow-hidden rounded-xl border border-border-strong bg-surface-raised/95 px-4 py-3 shadow-elevated-lg backdrop-blur-xl"
      role="alert"
    >
      <Icon size={18} className={`mt-0.5 flex-shrink-0 ${color}`} />
      <p className="flex-1 text-sm text-foreground">{t.message}</p>
      <button onClick={onClose} className="rounded p-0.5 text-foreground-subtle transition-colors hover:text-foreground" aria-label="Dismiss notification">
        <X size={14} />
      </button>
      <motion.span
        className={`absolute bottom-0 left-0 h-[2px] ${bar} opacity-60`}
        initial={{ width: "100%" }}
        animate={{ width: "0%" }}
        transition={{ duration: t.duration / 1000, ease: "linear" }}
      />
    </motion.div>
  );
}

export function ToastContainer() {
  const [toasts, setToasts] = useState([]);
  useEffect(() => {
    const handler = (toast) => setToasts((prev) => [...prev.slice(-3), toast]);
    listeners.add(handler);
    return () => listeners.delete(handler);
  }, []);
  return (
    <div className="pointer-events-none fixed right-4 top-4 z-[9999] flex flex-col items-end gap-2" aria-live="polite">
      <AnimatePresence initial={false}>
        {toasts.map((t) => (
          <ToastItem key={t.id} t={t} onClose={() => setToasts((p) => p.filter((x) => x.id !== t.id))} />
        ))}
      </AnimatePresence>
    </div>
  );
}

export default ToastItem;
