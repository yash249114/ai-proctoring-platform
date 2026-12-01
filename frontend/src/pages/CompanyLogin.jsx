import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Lock, Mail } from "lucide-react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import AuthLayout, { FormError, FormSuccess } from "../components/layout/AuthLayout";
import Button from "../components/ui/Button";
import { Checkbox, Input } from "../components/ui/Input";
import { errMsg } from "../lib/cn";

export default function CompanyLogin() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const [form, setForm] = useState({ email: location.state?.email || "", password: "", remember_me: true });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/company/login", form);
      await login(data.access_token, "company", {
        company_id: data.company_id,
        company_name: data.company_name,
        email: data.email,
      });
      navigate(location.state?.from || "/company/dashboard", { replace: true });
    } catch (err) {
      setError(errMsg(err, "Invalid email or password"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to your hiring workspace."
      back="/login"
      footer={<>New to Albus? <Link to="/company/register" className="font-medium text-foreground underline-offset-4 hover:underline">Create a workspace</Link></>}
    >
      <form onSubmit={submit} className="space-y-4">
        <FormSuccess>{location.state?.message}</FormSuccess>
        <FormError>{error}</FormError>
        <Input label="Work email" type="email" icon={Mail} placeholder="you@company.com" autoComplete="email" required autoFocus
          value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <Input label="Password" type="password" icon={Lock} placeholder="••••••••" autoComplete="current-password" required
          value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <div className="flex items-center justify-between pt-1">
          <Checkbox checked={form.remember_me} onChange={(v) => setForm({ ...form, remember_me: v })} label="Keep me signed in" />
        </div>
        <Button type="submit" size="lg" className="w-full" loading={loading} iconRight={ArrowRight}>Sign in</Button>
      </form>
    </AuthLayout>
  );
}
