import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Copy, KeyRound, ShieldCheck, Smartphone } from "lucide-react";
import api from "../../api/axios";
import Button from "../ui/Button";
import { FormError } from "../layout/AuthLayout";
import { showToast } from "../ui/Toast";
import { errMsg } from "../../lib/cn";

export function CodeInput({ value, onChange, autoFocus = true }) {
  return (
    <input
      autoFocus={autoFocus}
      inputMode="numeric"
      autoComplete="one-time-code"
      aria-label="6-digit code"
      placeholder="000000"
      maxLength={6}
      value={value}
      onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, 6))}
      className="input-field h-14 w-full text-center font-mono text-2xl tracking-[0.6em] placeholder:text-foreground-subtle/40"
    />
  );
}

export function SetupCard({ setup }) {
  if (!setup) return <div className="h-[260px] animate-pulse rounded-2xl bg-foreground/5" />;
  return (
    <div className="space-y-4">
      <ol className="space-y-2 text-[13px] text-foreground-muted">
        <li className="flex gap-2"><Smartphone size={15} className="mt-0.5 flex-shrink-0 text-accent" /> Open Google Authenticator, Microsoft Authenticator, Authy or any TOTP app.</li>
        <li className="flex gap-2"><KeyRound size={15} className="mt-0.5 flex-shrink-0 text-accent" /> Scan this code, then enter the 6-digit code it shows.</li>
      </ol>
      <div className="flex justify-center">
        <img src={setup.qr} alt="Authenticator QR code" className="h-48 w-48 rounded-2xl bg-white p-2" />
      </div>
      <button
        type="button"
        onClick={() => { navigator.clipboard?.writeText(setup.secret); showToast("Setup key copied", "success"); }}
        className="flex w-full items-center justify-between gap-2 rounded-xl border border-border bg-surface-sunken/50 px-3 py-2 text-left"
      >
        <span className="min-w-0">
          <span className="block text-[11px] text-foreground-subtle">Can&apos;t scan? Enter this key</span>
          <span className="block truncate font-mono text-[13px] tracking-wider text-foreground">{setup.secret.match(/.{1,4}/g).join(" ")}</span>
        </span>
        <Copy size={14} className="flex-shrink-0 text-foreground-subtle" />
      </button>
    </div>
  );
}

/** Second sign-in step: enroll (setup) or verify a TOTP code. Calls onDone(tokens). */
export default function MfaStep({ mfaToken, mode, onDone, onCancel }) {
  const [setup, setSetup] = useState(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (mode !== "setup") return;
    api.post("/auth/mfa/setup", { mfa_token: mfaToken }).then((r) => setSetup(r.data)).catch((e) => setError(errMsg(e, "Could not start setup")));
  }, [mode, mfaToken]);

  const submit = async (e) => {
    e?.preventDefault();
    if (code.length !== 6) return setError("Enter the 6-digit code from your app.");
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/mfa/verify", { mfa_token: mfaToken, code });
      onDone(data);
    } catch (err) {
      setError(errMsg(err, "Invalid code"));
      setCode("");
      setLoading(false);
    }
  };

  useEffect(() => { if (code.length === 6 && !loading) submit(); }, [code]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <motion.form initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} onSubmit={submit} className="space-y-5">
      <div className="flex items-center gap-3 rounded-xl border border-accent/25 bg-accent/[0.07] p-3 text-[13px] text-foreground">
        <ShieldCheck size={18} className="flex-shrink-0 text-accent" />
        {mode === "setup" ? "Two-factor authentication is required. Set it up once to continue." : "Enter the code from your authenticator app."}
      </div>
      <FormError>{error}</FormError>
      {mode === "setup" && <SetupCard setup={setup} />}
      <CodeInput value={code} onChange={setCode} autoFocus={mode !== "setup"} />
      <Button type="submit" size="lg" className="w-full" loading={loading}>{mode === "setup" ? "Verify and finish" : "Verify"}</Button>
      {onCancel && <button type="button" onClick={onCancel} className="w-full text-center text-[13px] text-foreground-muted hover:text-foreground">Use a different account</button>}
    </motion.form>
  );
}
