import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CameraOff, ChevronDown, ChevronUp, ScanFace, UserX } from "lucide-react";
import { cn } from "../../lib/cn";

export default function ProctorCam({ attach, status, error, facePresent, onRetry }) {
  const [open, setOpen] = useState(true);
  const live = status === "live";
  return (
    <motion.div
      drag
      dragMomentum={false}
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay: 0.4, type: "spring", stiffness: 300, damping: 28 }}
      className="fixed bottom-10 right-4 z-40 w-[200px] cursor-grab overflow-hidden rounded-2xl border border-border-strong bg-surface-raised/95 shadow-elevated-lg backdrop-blur-xl active:cursor-grabbing"
    >
      <div className="flex items-center gap-2 px-3 py-2">
        <span className="relative flex h-2 w-2">
          {live && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-red-400 opacity-60" />}
          <span className={cn("relative inline-flex h-2 w-2 rounded-full", live ? "bg-red-400" : "bg-foreground-subtle")} />
        </span>
        <span className="text-[11px] font-medium text-foreground">{live ? "Proctoring" : status === "starting" ? "Starting camera" : "Camera off"}</span>
        <button onPointerDown={(e) => e.stopPropagation()} onClick={() => setOpen((o) => !o)} className="ml-auto rounded p-0.5 text-foreground-subtle hover:text-foreground" aria-label={open ? "Minimise camera" : "Expand camera"}>
          {open ? <ChevronDown size={14} /> : <ChevronUp size={14} />}
        </button>
      </div>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div initial={{ height: 0 }} animate={{ height: "auto" }} exit={{ height: 0 }} className="overflow-hidden">
            <div className="relative aspect-[4/3] bg-black">
              <video ref={attach} muted playsInline autoPlay className={cn("h-full w-full -scale-x-100 object-cover transition-opacity", live ? "opacity-100" : "opacity-0")} />
              {!live && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 p-3 text-center">
                  <CameraOff size={20} className="text-foreground-subtle" />
                  <p className="text-[11px] text-foreground-muted">{error || (status === "denied" ? "Camera access was blocked." : status === "unavailable" ? "No camera available." : "Requesting access…")}</p>
                  {(status === "denied" || status === "unavailable") && (
                    <button onPointerDown={(e) => e.stopPropagation()} onClick={onRetry} className="rounded-md border border-border px-2 py-0.5 text-[11px] text-foreground hover:bg-foreground/5">Retry</button>
                  )}
                </div>
              )}
              {live && facePresent != null && (
                <div className={cn("absolute bottom-2 left-2 flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium backdrop-blur", facePresent ? "bg-emerald-500/20 text-emerald-300" : "bg-red-500/25 text-red-300")}>
                  {facePresent ? <ScanFace size={11} /> : <UserX size={11} />}
                  {facePresent ? "Face detected" : "No face"}
                </div>
              )}
              {live && <div className="pointer-events-none absolute inset-0 rounded-b-2xl ring-1 ring-inset ring-white/10" />}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
