import { motion } from "framer-motion";
import { Check, EyeOff, Info, Award } from "lucide-react";
import Badge from "../ui/Badge";
import { cn } from "../../lib/cn";

const diffVariant = { easy: "passed", medium: "warning", hard: "failed" };

function Block({ label, children }) {
  return (
    <div>
      <p className="mb-1.5 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle">{label}</p>
      <pre className="overflow-x-auto rounded-xl border border-border bg-surface-sunken/60 px-3.5 py-2.5 font-mono text-[12.5px] leading-relaxed text-foreground/90">{children}</pre>
    </div>
  );
}

export function ProblemStatement({ q, index }) {
  const isCoding = q.type === "coding";
  return (
    <motion.div key={q.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }} className="space-y-5">
      <div>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs text-foreground-subtle">Q{index + 1}</span>
          <Badge variant="accent">{q.type}</Badge>
          <Badge variant={diffVariant[q.difficulty] || "info"}>{q.difficulty}</Badge>
          <span className="ml-auto flex items-center gap-1 text-xs text-foreground-muted"><Award size={12} /> {q.points ?? 10} pts</span>
        </div>
        <h2 className="text-xl font-semibold tracking-tight text-foreground">{q.title}</h2>
      </div>
      {q.image_url && <img src={q.image_url} alt="" className="max-h-56 rounded-xl border border-border" loading="lazy" />}
      <div className="whitespace-pre-wrap text-[14px] leading-7 text-foreground/80">{q.description}</div>
      {isCoding && q.constraints && (
        <div className="rounded-xl border border-border bg-surface-overlay/40 p-3.5">
          <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle"><Info size={12} /> Constraints</p>
          <p className="whitespace-pre-wrap font-mono text-[12.5px] leading-relaxed text-foreground-muted">{q.constraints}</p>
        </div>
      )}
      {isCoding && (q.test_cases?.length ? (
        q.test_cases.slice(0, 2).map((tc, i) => (
          <div key={i} className="space-y-2.5">
            <p className="text-sm font-medium text-foreground">Example {i + 1}</p>
            <Block label="Input">{tc.input || " "}</Block>
            <Block label="Output">{tc.expected_output || " "}</Block>
          </div>
        ))
      ) : (
        <>
          {q.sample_input && <Block label="Sample input">{q.sample_input}</Block>}
          {q.sample_output && <Block label="Sample output">{q.sample_output}</Block>}
        </>
      ))}
      {isCoding && q.hidden_test_count > 0 && (
        <p className="flex items-center gap-2 text-xs text-foreground-subtle">
          <EyeOff size={13} /> Your final score also includes {q.hidden_test_count} hidden test case{q.hidden_test_count > 1 ? "s" : ""}.
        </p>
      )}
    </motion.div>
  );
}

export function MCQOptions({ q, answer, onAnswer }) {
  return (
    <div className="space-y-2.5" role="radiogroup" aria-label="Answer options">
      {(q.options || []).map((opt, i) => {
        const selected = answer === opt;
        return (
          <motion.button
            key={i}
            role="radio"
            aria-checked={selected}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            onClick={() => onAnswer(opt)}
            className={cn(
              "group flex w-full items-center gap-4 rounded-2xl border p-4 text-left transition-all duration-200",
              selected ? "border-accent/60 bg-accent/[0.08] shadow-glow" : "border-border bg-surface-raised hover:-translate-y-0.5 hover:border-border-strong hover:bg-surface-overlay/60"
            )}
          >
            <span className={cn("flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg border font-mono text-xs font-semibold transition-all",
              selected ? "border-accent bg-accent text-white" : "border-border-strong text-foreground-muted group-hover:text-foreground")}>
              {selected ? <Check size={15} /> : String.fromCharCode(65 + i)}
            </span>
            <span className={cn("text-[14px]", selected ? "text-foreground" : "text-foreground/85")}>{opt}</span>
            <kbd className="kbd ml-auto hidden sm:inline-flex">{i + 1}</kbd>
          </motion.button>
        );
      })}
    </div>
  );
}
