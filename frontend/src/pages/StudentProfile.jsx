import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Copy, Fingerprint, Save, ShieldCheck, ShieldOff, Trash2 } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Modal from "../components/ui/Modal";
import { Input, Textarea } from "../components/ui/Input";
import { CardSkeleton } from "../components/ui/Skeleton";
import { CodeInput, SetupCard } from "../components/auth/MfaStep";
import { showToast } from "../components/ui/Toast";
import { useAuth } from "../context/AuthContext";
import useApi from "../hooks/useApi";
import api from "../api/axios";
import { errMsg } from "../lib/cn";

const FIELDS = [
  ["name", "Full name"], ["phone", "Phone"], ["college", "College / university"], ["degree", "Degree"],
  ["branch", "Branch / major"], ["graduation_year", "Graduation year"], ["location", "Location"],
  ["github", "GitHub URL"], ["linkedin", "LinkedIn URL"],
];

export default function StudentProfile() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const { data, loading, setData } = useApi("/student/me");
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [mfa, setMfa] = useState(null); // {mode:"enable", setup} | {mode:"disable"}
  const [code, setCode] = useState("");
  const [pwd, setPwd] = useState("");
  const [del, setDel] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (data) setForm({ ...data, skills: (data.skills || []).join(", "), graduation_year: data.graduation_year || "" });
  }, [data]);

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const body = Object.fromEntries(FIELDS.map(([k]) => [k, form[k] ?? ""]));
      body.graduation_year = form.graduation_year ? Number(form.graduation_year) : null;
      body.skills = form.skills.split(",").map((s) => s.trim()).filter(Boolean);
      body.bio = form.bio || "";
      if (body.graduation_year == null) delete body.graduation_year;
      const { data: updated } = await api.put("/student/profile", body);
      setData(updated);
      showToast("Profile saved", "success");
    } catch (err) {
      showToast(errMsg(err, "Could not save"), "error");
    } finally {
      setSaving(false);
    }
  };

  const startMfa = async () => {
    try {
      const { data: setup } = await api.post("/student/mfa/setup");
      setCode("");
      setMfa({ mode: "enable", setup });
    } catch (err) { showToast(errMsg(err), "error"); }
  };

  const confirmMfa = async () => {
    setBusy(true);
    try {
      if (mfa.mode === "enable") await api.post("/student/mfa/enable", { code });
      else await api.post("/student/mfa/disable", { code, password: pwd });
      setData({ ...data, mfa_enabled: mfa.mode === "enable" });
      showToast(mfa.mode === "enable" ? "Two-factor authentication is on" : "Two-factor authentication is off", "success");
      setMfa(null); setPwd(""); setCode("");
    } catch (err) { showToast(errMsg(err, "Invalid code"), "error"); }
    finally { setBusy(false); }
  };

  const deleteAccount = async () => {
    setBusy(true);
    try {
      await api.post("/student/account/delete", { password: pwd, code: code || null });
      showToast("Account deleted", "success");
      logout();
      navigate("/", { replace: true });
    } catch (err) { showToast(errMsg(err, "Could not delete"), "error"); setBusy(false); }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <DashboardLayout>
      <PageHeader eyebrow="Profile" title="Student details" description="Companies see this when they look up your Albus ID." />
      {loading || !form ? <CardSkeleton /> : (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
          <Card as="form" onSubmit={save} className="space-y-5">
            <CardHeader title="About you" description="Keep this current so recruiters can match you to the right roles." />
            <div className="grid gap-4 sm:grid-cols-2">
              {FIELDS.map(([k, l]) => (
                <Input key={k} label={l} value={form[k] ?? ""} onChange={set(k)} type={k === "graduation_year" ? "number" : "text"} required={k === "name"} />
              ))}
            </div>
            <Input label="Skills" hint="Comma separated, e.g. Python, React, SQL" value={form.skills} onChange={set("skills")} />
            <Textarea label="Bio" value={form.bio || ""} onChange={set("bio")} maxLength={1000} />
            <div className="flex justify-end"><Button type="submit" icon={Save} loading={saving}>Save profile</Button></div>
          </Card>

          <div className="space-y-6">
            <Card className="relative overflow-hidden text-center">
              <div className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-accent/25 blur-3xl" />
              <Fingerprint className="mx-auto text-accent" size={24} />
              <p className="mt-2 text-[11px] uppercase tracking-[0.16em] text-foreground-subtle">Albus ID</p>
              <p className="mt-1 font-mono text-2xl font-semibold tracking-[0.16em] text-foreground">{data.albus_id}</p>
              <button onClick={() => { navigator.clipboard?.writeText(data.albus_id); showToast("Copied", "success"); }} className="mt-2 inline-flex items-center gap-1 text-xs text-foreground-muted hover:text-foreground"><Copy size={12} /> Copy</button>
              <p className="mt-3 text-xs text-foreground-subtle">Permanent and unique to you. {data.email}</p>
            </Card>

            <Card className="space-y-3">
              <CardHeader icon={data.mfa_enabled ? ShieldCheck : ShieldOff} title="Two-factor authentication"
                description={data.mfa_enabled ? "On. Sign-ins need a code from your authenticator app." : "Protect your account with an authenticator app."} />
              {data.mfa_enabled
                ? <Button variant="secondary" className="w-full" onClick={() => { setCode(""); setMfa({ mode: "disable" }); }}>Turn off</Button>
                : <Button className="w-full" icon={ShieldCheck} onClick={startMfa}>Turn on</Button>}
            </Card>

            <Card className="space-y-3 border-red-500/20">
              <CardHeader icon={Trash2} title="Delete account" description="Removes your profile permanently. Your Albus ID is retired and never reissued." />
              <Button variant="danger" className="w-full" onClick={() => { setPwd(""); setCode(""); setDel(true); }}>Delete my account</Button>
            </Card>
          </div>
        </div>
      )}

      <Modal isOpen={!!mfa} onClose={() => !busy && setMfa(null)} title={mfa?.mode === "enable" ? "Set up authenticator" : "Turn off two-factor"}
        footer={<><Button variant="ghost" onClick={() => setMfa(null)}>Cancel</Button><Button loading={busy} disabled={code.length !== 6} onClick={confirmMfa}>Confirm</Button></>}>
        <div className="space-y-4">
          {mfa?.mode === "enable" && <SetupCard setup={mfa.setup} />}
          {mfa?.mode === "disable" && <Input label="Password" type="password" value={pwd} onChange={(e) => setPwd(e.target.value)} />}
          <CodeInput value={code} onChange={setCode} autoFocus={mfa?.mode !== "enable"} />
        </div>
      </Modal>

      <Modal isOpen={del} onClose={() => !busy && setDel(false)} title="Delete your account?" description="This cannot be undone."
        footer={<><Button variant="ghost" onClick={() => setDel(false)}>Cancel</Button><Button variant="danger" loading={busy} disabled={!pwd || (data?.mfa_enabled && code.length !== 6)} onClick={deleteAccount}>Delete permanently</Button></>}>
        <div className="space-y-4">
          <Input label="Password" type="password" value={pwd} onChange={(e) => setPwd(e.target.value)} autoFocus />
          {data?.mfa_enabled && <CodeInput value={code} onChange={setCode} autoFocus={false} />}
        </div>
      </Modal>
    </DashboardLayout>
  );
}
