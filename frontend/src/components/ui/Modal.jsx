import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { cn } from "../../lib/cn";

const sizeClasses = { sm: "max-w-sm", md: "max-w-lg", lg: "max-w-2xl", xl: "max-w-4xl", full: "max-w-[95vw]" };

export default function Modal({ isOpen, onClose, title, description, children, footer, size = "md", dismissable = true }) {
  const contentRef = useRef(null);

  useEffect(() => {
    if (!isOpen) return;
    const prev = document.activeElement;
    const t = setTimeout(() => contentRef.current?.focus(), 20);
    const handler = (e) => {
      if (e.key === "Escape" && dismissable) onClose?.();
      if (e.key === "Tab") {
        const f = contentRef.current?.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
        if (!f?.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener("keydown", handler);
    document.body.style.overflow = "hidden";
    return () => {
      clearTimeout(t);
      document.removeEventListener("keydown", handler);
      document.body.style.overflow = "";
      prev?.focus?.();
    };
  }, [isOpen, onClose, dismissable]);

  return createPortal(
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="fixed inset-0 z-[100] flex items-center justify-center p-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
          role="dialog"
          aria-modal="true"
          aria-label={title}
        >
          <div className="absolute inset-0 bg-black/60 backdrop-blur-md" onClick={() => dismissable && onClose?.()} />
          <motion.div
            ref={contentRef}
            tabIndex={-1}
            initial={{ opacity: 0, scale: 0.96, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 8 }}
            transition={{ type: "spring", stiffness: 380, damping: 32 }}
            className={cn("relative flex max-h-[88vh] w-full flex-col overflow-hidden rounded-2xl border border-border-strong bg-surface-raised shadow-elevated-lg outline-none", sizeClasses[size] || sizeClasses.md)}
          >
            <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent/60 to-transparent" />
            {title && (
              <div className="flex items-start justify-between gap-4 border-b border-border px-6 py-4">
                <div>
                  <h3 className="text-base font-semibold text-foreground">{title}</h3>
                  {description && <p className="mt-0.5 text-sm text-foreground-muted">{description}</p>}
                </div>
                {onClose && dismissable && (
                  <button onClick={onClose} className="rounded-lg p-1.5 text-foreground-subtle transition-colors hover:bg-foreground/5 hover:text-foreground" aria-label="Close">
                    <X size={16} />
                  </button>
                )}
              </div>
            )}
            <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
            {footer && <div className="flex items-center justify-end gap-2.5 border-t border-border bg-surface/40 px-6 py-3.5">{footer}</div>}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body
  );
}
