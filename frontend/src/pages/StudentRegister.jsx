import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, Copy, Fingerprint, Lock, Mail, User } from "lucide-react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import AuthLayout, { FormError } from "../components/layout/AuthLayout";
import Button from "../components/ui/Button";
import { Checkbox, Input } from "../components/ui/Input";
import Recaptcha from "../components/auth/Recaptcha";
import { showToast } from "../components/ui/Toast";
import { errMsg } from "../lib/cn";

export default function StudentRegister() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [terms, setTerms] = useState(false);
  const [captcha, setCaptcha] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [created, setCreated] = useState(null);
  const captchaRef = useRef(null);
  const mismatch = form.confirm && form.confirm !== form.password;
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) return setError("Password needs 8+ characters with letters and numbers.");
    if (mismatch) return setError("Passwords do not match.");
    if (!terms) return setError("Please accept the terms to continue.");
    if (!captcha) return setError("Please confirm you're not a robot.");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/student/register", {
        name: form.name.trim(), email: form.email.trim(), password: form.password, confirm_password: form.confirm,
        terms_accepted: true, captcha_token: captcha === "disabled" ? null : captcha,
      });
      await login(data.access_token, "student", { student_id: data.student_id, name: data.name, email: data.email, albus_id: data.albus_id });
      setCreated(data);
    } catch (err) {
      setError(errMsg(err, "Could not create your account"));
      captchaRef.current?.reset();
    } finally {
      setLoading(false);
    }
  };

  if (created) {
    return (
      <AuthLayout title="You're on Albus" subtitle="This is your permanent Albus ID. Companies use it to find you and send assessments." back="/">
        <motion.div initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} className="card relative overflow-hidden p-6 text-center">
          <div className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-accent/25 blur-3xl" />
          <Fingerprint className="mx-auto text-accent" size={28} />
          <p className="mt-3 text-xs uppercase tracking-[0.16em] text-foreground-subtle">Albus ID</p>
          <p className="mt-1 font-mono text-3xl font-semibold tracking-[0.18em] text-foreground">{created.albus_id}</p>
          <button onClick={() => { navigator.clipboard?.writeText(created.albus_id); showToast("Albus ID copied", "success"); }}
            className="mx-auto mt-3 inline-flex items-center gap-1.5 text-[13px] text-foreground-muted hover:text-foreground">
            <Copy size={13} /> Copy
          </button>
        </motion.div>
        <Button size="lg" className="mt-6 w-full" iconRight={ArrowRight} onClick={() => navigate("/student/profile", { replace: true })}>Complete my profile</Button>
        <Button size="lg" variant="ghost" className="mt-2 w-full" onClick={() => navigate("/student/dashboard", { replace: true })}>Go to dashboard</Button>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Create your student account"
      subtitle="Get a permanent Albus ID, take live exams and track your results."
      back="/login"
      points={["One Albus ID for every company", "Live exams and instant results", "Two-factor security for your account"]}
      footer={<>Already have an account? <Link to="/student/login" className="font-medium text-foreground underline-offset-4 hover:underline">Sign in</Link></>}
    >
      <form onSubmit={submit} className="space-y-4">
        <FormError>{error}</FormError>
        <Input label="Full name" icon={User} required autoFocus autoComplete="name" value={form.name} onChange={set("name")} />
        <Input label="Email" type="email" icon={Mail} required autoComplete="email" value={form.email} onChange={set("email")} />
        <Input label="Password" type="password" icon={Lock} placeholder="8+ characters, letters and numbers" required autoComplete="new-password" value={form.password} onChange={set("password")} />
        <Input label="Confirm password" type="password" icon={Lock} required autoComplete="new-password" value={form.confirm} onChange={set("confirm")} error={mismatch ? "Passwords do not match" : ""} />
        <Checkbox checked={terms} onChange={setTerms} label="I agree to the terms of service and proctoring policy" />
        <Recaptcha ref={captchaRef} onChange={setCaptcha} />
        <Button type="submit" size="lg" className="w-full" loading={loading} iconRight={ArrowRight}>Create account</Button>
      </form>
    </AuthLayout>
  );
}
