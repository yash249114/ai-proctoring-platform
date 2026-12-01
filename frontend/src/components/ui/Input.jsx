import { forwardRef, useId, useState } from "react";
import { Eye, EyeOff, ChevronDown } from "lucide-react";
import { cn } from "../../lib/cn";

export function Field({ label, hint, error, htmlFor, children, className, required }) {
  return (
    <div className={cn("space-y-1.5", className)}>
      {label && (
        <label htmlFor={htmlFor} className="flex items-center gap-1 text-[13px] font-medium text-foreground/90">
          {label}
          {required && <span className="text-accent">*</span>}
        </label>
      )}
      {children}
      {error ? (
        <p className="animate-slide-down text-xs text-danger" role="alert">{error}</p>
      ) : hint ? (
        <p className="text-xs text-foreground-subtle">{hint}</p>
      ) : null}
    </div>
  );
}

export const Input = forwardRef(function Input(
  { label, hint, error, icon: Icon, className, wrapperClassName, type = "text", required, id, ...props },
  ref
) {
  const auto = useId();
  const inputId = id || auto;
  const [show, setShow] = useState(false);
  const isPwd = type === "password";
  return (
    <Field label={label} hint={hint} error={error} htmlFor={inputId} className={wrapperClassName} required={required}>
      <div className="group relative">
        {Icon && (
          <Icon
            size={16}
            className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-foreground-subtle transition-colors group-focus-within:text-accent"
          />
        )}
        <input
          ref={ref}
          id={inputId}
          type={isPwd && show ? "text" : type}
          required={required}
          aria-invalid={!!error || undefined}
          className={cn("input-field h-11", Icon && "pl-10", isPwd && "pr-10", error && "!border-danger/60", className)}
          {...props}
        />
        {isPwd && (
          <button
            type="button"
            tabIndex={-1}
            onClick={() => setShow((s) => !s)}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-foreground-subtle transition-colors hover:text-foreground"
            aria-label={show ? "Hide password" : "Show password"}
          >
            {show ? <EyeOff size={15} /> : <Eye size={15} />}
          </button>
        )}
      </div>
    </Field>
  );
});

export const Textarea = forwardRef(function Textarea({ label, hint, error, className, wrapperClassName, required, id, mono, ...props }, ref) {
  const auto = useId();
  const tid = id || auto;
  return (
    <Field label={label} hint={hint} error={error} htmlFor={tid} className={wrapperClassName} required={required}>
      <textarea
        ref={ref}
        id={tid}
        required={required}
        className={cn("input-field min-h-[96px] resize-y leading-relaxed", mono && "font-mono text-[13px]", className)}
        {...props}
      />
    </Field>
  );
});

export const Select = forwardRef(function Select({ label, hint, error, className, wrapperClassName, children, id, required, ...props }, ref) {
  const auto = useId();
  const sid = id || auto;
  return (
    <Field label={label} hint={hint} error={error} htmlFor={sid} className={wrapperClassName} required={required}>
      <div className="relative">
        <select ref={ref} id={sid} required={required} className={cn("input-field h-11 cursor-pointer appearance-none pr-9", className)} {...props}>
          {children}
        </select>
        <ChevronDown size={15} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-foreground-subtle" />
      </div>
    </Field>
  );
});

export function Checkbox({ checked, onChange, label, className, id }) {
  const auto = useId();
  const cid = id || auto;
  return (
    <label htmlFor={cid} className={cn("group inline-flex cursor-pointer select-none items-center gap-2.5 text-[13px] text-foreground-muted", className)}>
      <span className="relative flex h-[18px] w-[18px] items-center justify-center">
        <input id={cid} type="checkbox" checked={checked} onChange={(e) => onChange?.(e.target.checked)} className="peer sr-only" />
        <span className="absolute inset-0 rounded-[5px] border border-border-strong bg-surface-sunken transition-all peer-checked:border-accent peer-checked:bg-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent/50" />
        <svg viewBox="0 0 16 16" className="relative h-3 w-3 scale-50 text-white opacity-0 transition-all peer-checked:scale-100 peer-checked:opacity-100">
          <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
      {label}
    </label>
  );
}

export function Switch({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange?.(!checked)}
      className="inline-flex items-center gap-2.5 text-[13px] text-foreground-muted"
    >
      <span className={cn("relative h-5 w-9 rounded-full border transition-colors duration-200", checked ? "border-accent bg-accent" : "border-border-strong bg-surface-overlay")}>
        <span className={cn("absolute top-0.5 h-3.5 w-3.5 rounded-full bg-white shadow transition-all duration-300 ease-out-expo", checked ? "left-[18px]" : "left-0.5")} />
      </span>
      {label}
    </button>
  );
}
