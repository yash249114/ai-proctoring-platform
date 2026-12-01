import { motion, AnimatePresence } from "framer-motion";
import { ShieldX } from "lucide-react";
import Spinner from "../ui/Spinner";

export default function ProctorOverlay({ show, reason }) {
  return (
    <AnimatePresence>
      {show && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="fixed inset-0 z-[200] flex items-center justify-center bg-black/85 p-6 backdrop-blur-xl">
          <motion.div initial={{ scale: 0.92, y: 10 }} animate={{ scale: 1, y: 0 }} className="w-full max-w-md rounded-2xl border border-red-500/30 bg-surface-raised p-8 text-center shadow-elevated-lg">
            <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-500/10 text-red-400 ring-1 ring-red-500/30">
              <ShieldX size={26} />
            </div>
            <h2 className="text-xl font-semibold text-foreground">Assessment ended</h2>
            <p className="mt-2 text-sm text-foreground-muted">{reason || "A proctoring rule was violated."}</p>
            <p className="mt-6 flex items-center justify-center gap-2 text-xs text-foreground-subtle"><Spinner size={12} /> Saving your answers…</p>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
