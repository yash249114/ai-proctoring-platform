import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Lock, IdCard, Camera, Wifi, Monitor } from "lucide-react";
import { motion } from "framer-motion";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import AuthLayout, { FormError } from "../components/layout/AuthLayout";
import Button from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { errMsg } from "../lib/cn";
import Recaptcha from "../components/auth/Recaptcha";
import MfaStep from "../components/auth/MfaStep";

const checks = [
  { icon: Camera, t: "Webcam access", d: "Your camera stays on for the whole assessment." },
  { icon: Monitor, t: "Full-screen mode", d: "Leaving the tab is recorded as a violation." },
  { icon: Wifi, t: "Stable connection", d: "Answers autosave; you can resume after a drop." },
];

export default function StudentLogin() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ username: "", password: "", remember_me: true });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [captcha, setCaptcha] = useState(null);
  const [mfa, setMfa] = useState(null);
  const captchaRef = useRef(null);

  const finish = async (data) => {
    await login(data.access_token, "student", { student_id: data.student_id, name: data.name, email: data.email, albus_id: data.albus_id });
    navigate("/student/dashboard", { replace: true });
  };

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!captcha) return setError("Please confirm you're not a robot.");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/student/login", { ...form, captcha_token: captcha === "disabled" ? null : captcha });
      if (data.mfa_token) setMfa({ token: data.mfa_token, mode: "verify" });
      else await finish(data);
    } catch (err) {
      setError(errMsg(err, "Invalid Albus ID or password"));
      captchaRef.current?.reset();
    } finally {
      setLoading(false);
    }
  };

  if (mfa) {
    return (
      <AuthLayout title="Two-factor verification" subtitle={form.username} back="/login">
        <MfaStep mfaToken={mfa.token} mode={mfa.mode} onDone={finish} onCancel={() => { setMfa(null); setCaptcha(null); }} />
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Student sign in"
      subtitle="Sign in with your Albus ID or email."
      back="/login"
      footer={<>New to Albus? <Link to="/student/register" className="font-medium text-foreground underline-offset-4 hover:underline">Create your student account</Link></>}
      aside={
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.16em] text-accent">Before you begin</p>
          <h2 className="mt-3 max-w-md text-2xl font-semibold tracking-tight text-foreground">A quick checklist for a smooth, fair assessment.</h2>
          <div className="mt-8 space-y-3">
            {checks.map((c, i) => (
              <motion.div key={c.t} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 + i * 0.1 }}
                className="flex gap-4 rounded-2xl border border-border bg-surface/60 p-4 backdrop-blur">
                <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-accent/10 text-accent"><c.icon size={17} /></div>
                <div>
                  <p className="text-sm font-medium text-foreground">{c.t}</p>
                  <p className="mt-0.5 text-[13px] text-foreground-muted">{c.d}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      }
    >
      <form onSubmit={submit} className="space-y-4">
        <FormError>{error}</FormError>
        <Input label="Albus ID or email" icon={IdCard} placeholder="e.g. a7k2m9q4x1" autoComplete="username" required autoFocus
          value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
        <Input label="Password" type="password" icon={Lock} placeholder="••••••••" autoComplete="current-password" required
          value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <Recaptcha ref={captchaRef} onChange={setCaptcha} />
        <Button type="submit" size="lg" className="w-full" loading={loading} iconRight={ArrowRight}>Sign in</Button>
      </form>
    </AuthLayout>
  );
}
