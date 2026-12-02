import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Lock, Mail, ShieldCheck } from "lucide-react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import AuthLayout, { FormError } from "../components/layout/AuthLayout";
import Button from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { errMsg } from "../lib/cn";
import Recaptcha from "../components/auth/Recaptcha";
import MfaStep from "../components/auth/MfaStep";

export default function AlbusLogin() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [captcha, setCaptcha] = useState(null);
  const [mfa, setMfa] = useState(null);
  const captchaRef = useRef(null);

  const finish = async (data) => {
    await login(data.access_token, "albus", { email: data.email });
    navigate("/albus/dashboard", { replace: true });
  };

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!captcha) return setError("Please confirm you're not a robot.");
    setLoading(true);
    try {
      const { data } = await api.post("/albus/login", { ...form, captcha_token: captcha === "disabled" ? null : captcha });
      setMfa({ token: data.mfa_token, mode: data.mfa_setup_required ? "setup" : "verify" });
    } catch (err) {
      setError(errMsg(err, "Invalid credentials"));
      captchaRef.current?.reset();
    } finally {
      setLoading(false);
    }
  };

  if (mfa) {
    return (
      <AuthLayout title="Two-factor verification" subtitle={form.email} back="/login">
        <MfaStep mfaToken={mfa.token} mode={mfa.mode} onDone={finish} onCancel={() => { setMfa(null); setCaptcha(null); }} />
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title={<span className="inline-flex items-center gap-2"><ShieldCheck className="text-accent" size={24} /> Platform admin</span>}
      subtitle="Restricted access. All sign-ins are audited."
      back="/login"
      points={["Verify and manage company workspaces", "Platform-wide usage and health", "Audit trail for every action"]}
    >
      <form onSubmit={submit} className="space-y-4">
        <FormError>{error}</FormError>
        <Input label="Admin email" type="email" icon={Mail} required autoFocus value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <Input label="Password" type="password" icon={Lock} required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <Recaptcha ref={captchaRef} onChange={setCaptcha} />
        <Button type="submit" size="lg" className="w-full" loading={loading} iconRight={ArrowRight}>Sign in</Button>
      </form>
    </AuthLayout>
  );
}
