import { AlertTriangle, CheckCircle2, Send } from "lucide-react";
import Modal from "../ui/Modal";
import Button from "../ui/Button";
import { ProgressBar } from "../ui/Progress";
import { cn } from "../../lib/cn";

export default function SubmissionModal({ show, questions = [], isAnswered, onCancel, onSubmit, submitting, onJump }) {
  const answered = questions.filter((q) => isAnswered(q)).length;
  const missing = questions.length - answered;
  return (
    <Modal
      isOpen={show}
      onClose={onCancel}
      title="Submit assessment?"
      description="You can't change answers after submitting."
      dismissable={!submitting}
      footer={
        <>
          <Button variant="ghost" onClick={onCancel} disabled={submitting}>Keep working</Button>
          <Button icon={Send} loading={submitting} onClick={onSubmit}>Submit now</Button>
        </>
      }
    >
      <div className="mb-4 flex items-center justify-between text-sm">
        <span className="text-foreground-muted">Progress</span>
        <span className="font-mono text-foreground">{answered}/{questions.length}</span>
      </div>
      <ProgressBar value={questions.length ? (answered / questions.length) * 100 : 0} tone={missing ? "warning" : "success"} />
      {missing > 0 && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/[0.07] p-3 text-[13px] text-amber-400">
          <AlertTriangle size={15} className="mt-0.5 flex-shrink-0" />
          {missing} question{missing > 1 ? "s are" : " is"} unanswered and will score zero.
        </div>
      )}
      <div className="mt-4 grid grid-cols-6 gap-1.5 sm:grid-cols-8">
        {questions.map((q, i) => {
          const ok = isAnswered(q);
          return (
            <button key={q.id} onClick={() => onJump(i)} disabled={submitting}
              className={cn("flex h-9 items-center justify-center rounded-lg border font-mono text-xs transition-all hover:scale-105",
                ok ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" : "border-border bg-surface-sunken text-foreground-subtle")}>
              {ok ? <CheckCircle2 size={13} /> : i + 1}
            </button>
          );
        })}
      </div>
    </Modal>
  );
}
