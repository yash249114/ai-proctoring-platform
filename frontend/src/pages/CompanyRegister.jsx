import { useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Building2, Lock, Mail } from "lucide-react";
import { motion } from "framer-motion";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import AuthLayout, { FormError } from "../components/layout/AuthLayout";
import Button from "../components/ui/Button";
import Modal from "../components/ui/Modal";
import { Checkbox, Input } from "../components/ui/Input";
import { cn, errMsg } from "../lib/cn";
import Recaptcha from "../components/auth/Recaptcha";
import MfaStep from "../components/auth/MfaStep";

const FREE = ["gmail.com","googlemail.com","yahoo.com","yahoo.co.in","outlook.com","hotmail.com","live.com","icloud.com","aol.com","proton.me","protonmail.com","rediffmail.com","zoho.com","gmx.com","yandex.com","mail.com"];
const personal = (e) => FREE.includes(e.split("@")[1]?.toLowerCase().trim());

function strength(pw) {
  let s = 0;
  if (pw.length >= 8) s++;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) s++;
  if (/\d/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 14) s++;
  return s;
}
const labels = ["Too short", "Weak", "Fair", "Good", "Strong"];
const colors = ["bg-red-400", "bg-red-400", "bg-amber-400", "bg-sky-400", "bg-emerald-400"];

const TERMS = [
  ["Acceptable use", "Use Albus only to run assessments for legitimate hiring or education. Do not upload malicious code or attempt to break the sandbox."],
  ["Candidate data", "You are responsible for having a lawful basis to collect candidate data, including webcam snapshots and proctoring signals."],
  ["Security", "Keep your credentials private. You are responsible for activity under your account."],
  ["Availability", "We work hard to keep Albus available but do not guarantee uninterrupted service."],
];

export default function CompanyRegister() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ company_name: "", email: "", password: "", confirm: "" });
  const [terms, setTerms] = useState(false);
  const [showTerms, setShowTerms] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [captcha, setCaptcha] = useState(null);
  const [mfa, setMfa] = useState(null);
  const captchaRef = useRef(null);
  const s = useMemo(() => strength(form.password), [form.password]);
  const mismatch = form.confirm && form.confirm !== form.password;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) return setError("Password needs 8+ characters with letters and numbers.");
    if (mismatch) return setError("Passwords do not match.");
    if (personal(form.email)) return setError("Use your company email address, not a personal mailbox.");
    if (!terms) return setError("Please accept the terms to continue.");
    if (!captcha) return setError("Please confirm you're not a robot.");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/company/register", {
        company_name: form.company_name.trim(),
        email: form.email.trim(),
        password: form.password,
        confirm_password: form.confirm,
        terms_accepted: true,
        captcha_token: captcha === "disabled" ? null : captcha,
      });
      setMfa(data.mfa_token);
    } catch (err) {
      setError(errMsg(err, "Registration failed"));
      captchaRef.current?.reset();
    } finally {
      setLoading(false);
    }
  };

  const finish = async (data) => {
    await login(data.access_token, "company", { company_id: data.company_id, company_name: data.company_name, email: data.email });
    navigate("/company/dashboard", { replace: true });
  };

  if (mfa) {
    return (
      <AuthLayout title="Secure your workspace" subtitle={`Workspace created for ${form.company_name}. One last step.`} back="/login">
        <MfaStep mfaToken={mfa} mode="setup" onDone={finish} />
      </AuthLayout>
    );
  }

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <AuthLayout
      title="Create your workspace"
      subtitle="Start running proctored technical assessments in minutes."
      back="/login"
      footer={<>Already have an account? <Link to="/company/login" className="font-medium text-foreground underline-offset-4 hover:underline">Sign in</Link></>}
    >
      <form onSubmit={submit} className="space-y-4">
        <FormError>{error}</FormError>
        <Input label="Company name" icon={Building2} placeholder="Acme Inc." required autoFocus value={form.company_name} onChange={set("company_name")} />
        <Input label="Company email" type="email" icon={Mail} placeholder="you@company.com" autoComplete="email" required value={form.email} onChange={set("email")}
          error={form.email.includes("@") && personal(form.email) ? "Personal mailboxes aren't accepted. Use your company domain." : ""} hint="We verify your organisation by its email domain." />
        <div>
          <Input label="Password" type="password" icon={Lock} placeholder="8+ characters, letters and numbers" autoComplete="new-password" required value={form.password} onChange={set("password")} />
          {form.password && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-2 flex items-center gap-2">
              <div className="flex flex-1 gap-1">
                {[0, 1, 2, 3].map((i) => (
                  <span key={i} className={cn("h-1 flex-1 rounded-full transition-colors duration-300", i < s ? colors[s] : "bg-foreground/10")} />
                ))}
              </div>
              <span className="w-16 text-right text-[11px] text-foreground-muted">{labels[s]}</span>
            </motion.div>
          )}
        </div>
        <Input label="Confirm password" type="password" icon={Lock} autoComplete="new-password" required value={form.confirm} onChange={set("confirm")} error={mismatch ? "Passwords do not match" : ""} />
        <div className="flex items-center gap-1 pt-1 text-[13px]">
          <Checkbox checked={terms} onChange={setTerms} label="I agree to the" />
          <button type="button" onClick={() => setShowTerms(true)} className="font-medium text-foreground underline-offset-4 hover:underline">terms of service</button>
        </div>
        <Recaptcha ref={captchaRef} onChange={setCaptcha} />
        <Button type="submit" size="lg" className="w-full" loading={loading} iconRight={ArrowRight}>Create workspace</Button>
      </form>

      <Modal isOpen={showTerms} onClose={() => setShowTerms(false)} title="Terms of service" size="lg"
        footer={<Button onClick={() => { setTerms(true); setShowTerms(false); }}>Accept terms</Button>}>
        <div className="space-y-5">
          {TERMS.map(([t, d], i) => (
            <div key={t}>
              <p className="text-sm font-medium text-foreground">{i + 1}. {t}</p>
              <p className="mt-1 text-sm leading-relaxed text-foreground-muted">{d}</p>
            </div>
          ))}
        </div>
      </Modal>
    </AuthLayout>
  );
}
