import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Code2, Calculator, Brain, BookText, Sigma, Puzzle, Link2, Download, Plus, Trash2, EyeOff, Eye, FlaskConical, ImagePlus, X, Save,
  CheckCircle2, XCircle, Wand2, Check,
} from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import Card, { CardHeader } from "../components/ui/Card";
import Button from "../components/ui/Button";
import { Input, Select, Textarea } from "../components/ui/Input";
import { showToast } from "../components/ui/Toast";
import { FormError } from "../components/layout/AuthLayout";
import { LANGUAGES, TEMPLATES } from "../components/editor/CodeEditorIDE";
import api from "../api/axios";
import { cn, errMsg } from "../lib/cn";

const TYPES = [
  { id: "coding", label: "Coding", icon: Code2 },
  { id: "aptitude", label: "Aptitude", icon: Calculator },
  { id: "reasoning", label: "Reasoning", icon: Brain },
  { id: "verbal", label: "Verbal", icon: BookText },
  { id: "maths", label: "Maths", icon: Sigma },
  { id: "custom", label: "Custom", icon: Puzzle },
];

const emptyCase = (hidden = false) => ({ input: "", expected_output: "", hidden });

export default function CreateQuestion() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    type: "coding", title: "", description: "", constraints: "", explanation: "", difficulty: "medium", tags: "", source_url: "", points: 10,
  });
  const [cases, setCases] = useState([emptyCase(), emptyCase(true)]);
  const [options, setOptions] = useState(["", "", "", ""]);
  const [correct, setCorrect] = useState(null);
  const [image, setImage] = useState(null);
  const [url, setUrl] = useState("");
  const [fetching, setFetching] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [ref, setRef] = useState({ language: "python", code: "", open: false });
  const [verify, setVerify] = useState(null);
  const [verifying, setVerifying] = useState(false);

  const isCoding = form.type === "coding";
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const setCase = (i, patch) => setCases((cs) => cs.map((c, j) => (j === i ? { ...c, ...patch } : c)));

  const fetchFromUrl = async () => {
    if (!url) return;
    setFetching(true);
    setError("");
    try {
      const { data } = await api.post("/scraper/fetch", { url });
      if (data.error) return setError(data.error);
      setForm((f) => ({ ...f, type: "coding", title: data.title || f.title, description: data.description || f.description, constraints: data.constraints || f.constraints, explanation: data.explanation || f.explanation, source_url: data.source_url || url, difficulty: data.difficulty || f.difficulty, tags: data.tags?.length ? data.tags.join(", ") : f.tags }));
      if (data.test_cases?.length) setCases([...data.test_cases.map((c) => ({ ...c, hidden: false })), emptyCase(true)]);
      else if (data.sample_input || data.sample_output) setCases((cs) => [{ input: data.sample_input || "", expected_output: data.sample_output || "", hidden: false }, ...cs.slice(1)]);
      showToast(data.test_cases?.length || data.sample_output ? "Imported with sample cases. Add hidden cases before saving." : "Imported, but no sample cases were found. Add them before saving.", "success");
    } catch (e) {
      setError(errMsg(e, "Failed to fetch question"));
    } finally {
      setFetching(false);
    }
  };

  const runReference = async (fill = false) => {
    if (!ref.code.trim()) return showToast("Write a reference solution first", "warning");
    setVerifying(true);
    setVerify(null);
    try {
      if (fill) {
        const outs = await Promise.all(cases.map((c) => api.post("/execute", { language: ref.language, code: ref.code, stdin: c.input })));
        const bad = outs.find((o) => o.data.status !== "success");
        if (bad) {
          setVerify({ status: bad.data.status, compile_output: bad.data.stderr });
        } else {
          setCases((cs) => cs.map((c, i) => ({ ...c, expected_output: outs[i].data.stdout.replace(/\s+$/, "") })));
          showToast("Expected outputs generated from your reference solution", "success");
        }
      } else {
        const { data } = await api.post("/execute/run", { language: ref.language, code: ref.code, test_cases: cases });
        setVerify(data);
      }
    } catch (e) {
      showToast(errMsg(e, "Execution failed"), "error");
    } finally {
      setVerifying(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.title.trim() || !form.description.trim()) return setError("Title and description are required.");
    const filled = cases.filter((c) => c.input.trim() || c.expected_output.trim());
    if (isCoding && !filled.length) return setError("Add at least one test case so submissions can be judged.");
    const opts = options.map((o) => o.trim()).filter(Boolean);
    if (!isCoding && form.type !== "custom" && opts.length < 2) return setError("Add at least two options.");
    if (!isCoding && form.type !== "custom" && (correct == null || !options[correct]?.trim())) return setError("Select the correct option.");

    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => v !== "" && v != null && fd.append(k, v));
    if (isCoding) {
      fd.append("test_cases", JSON.stringify(filled));
      const sample = filled.find((c) => !c.hidden) || filled[0];
      fd.append("sample_input", sample.input);
      fd.append("sample_output", sample.expected_output);
    } else {
      fd.append("options", JSON.stringify(opts));
      if (correct != null) fd.append("correct_answer", options[correct].trim());
    }
    if (image) fd.append("image", image);
    setSaving(true);
    try {
      await api.post("/questions/create", fd);
      showToast("Question saved to your bank", "success");
      navigate("/company/questions");
    } catch (err) {
      setError(errMsg(err, "Failed to create question"));
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout>
      <PageHeader
        eyebrow="Question bank"
        title="New question"
        description="Coding questions are auto-graded by test cases. Hidden cases are only used on final submit."
        actions={<Button form="qform" type="submit" icon={Save} loading={saving}>Save question</Button>}
      />

      <form id="qform" onSubmit={submit} className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_420px]">
        <div className="space-y-6">
          <FormError>{error}</FormError>

          <Card className="animate-slide-up">
            <p className="mb-3 text-[13px] font-medium text-foreground/90">Question type</p>
            <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
              {TYPES.map((t) => (
                <button key={t.id} type="button" onClick={() => setForm({ ...form, type: t.id })}
                  className={cn("group flex flex-col items-center gap-1.5 rounded-xl border px-2 py-3 text-xs font-medium transition-all duration-200",
                    form.type === t.id ? "border-accent/60 bg-accent/10 text-foreground shadow-glow" : "border-border text-foreground-muted hover:-translate-y-0.5 hover:border-border-strong hover:text-foreground")}>
                  <t.icon size={17} className={cn("transition-transform group-hover:scale-110", form.type === t.id && "text-accent")} /> {t.label}
                </button>
              ))}
            </div>
          </Card>

          {isCoding && (
            <Card className="animate-slide-up">
              <CardHeader title="Import from URL" description="LeetCode, Codeforces, CodeChef or GeeksforGeeks" icon={Link2} />
              <div className="mt-4 flex gap-2">
                <Input wrapperClassName="flex-1" placeholder="https://codeforces.com/problemset/problem/4/A" value={url} onChange={(e) => setUrl(e.target.value)} />
                <Button type="button" variant="secondary" icon={Download} loading={fetching} onClick={fetchFromUrl} className="h-11">Import</Button>
              </div>
            </Card>
          )}

          <Card className="space-y-4 animate-slide-up">
            <CardHeader title="Details" icon={BookText} />
            <Input label="Title" required value={form.title} onChange={set("title")} placeholder={isCoding ? "Two Sum" : "What is the next number in the series?"} />
            <Textarea label={isCoding ? "Problem statement" : "Question"} required rows={isCoding ? 8 : 4} value={form.description} onChange={set("description")}
              placeholder={isCoding ? "Describe the task, input format and output format…" : "Write the question…"} />
            {isCoding && <Textarea label="Constraints" rows={3} mono value={form.constraints} onChange={set("constraints")} placeholder={"1 ≤ n ≤ 10^5\n-10^9 ≤ a[i] ≤ 10^9"} />}
            <div className="grid gap-4 sm:grid-cols-3">
              <Select label="Difficulty" value={form.difficulty} onChange={set("difficulty")}>
                <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
              </Select>
              <Input label="Points" type="number" min={1} max={1000} value={form.points} onChange={set("points")} />
              <Input label="Tags" placeholder="arrays, hashing" value={form.tags} onChange={set("tags")} />
            </div>
            <div>
              <p className="mb-1.5 text-[13px] font-medium text-foreground/90">Image <span className="text-foreground-subtle">(optional)</span></p>
              {image ? (
                <div className="relative inline-block">
                  <img src={URL.createObjectURL(image)} alt="" className="max-h-40 rounded-xl border border-border" />
                  <button type="button" onClick={() => setImage(null)} className="absolute -right-2 -top-2 rounded-full border border-border bg-surface-raised p-1 text-foreground-muted hover:text-foreground" aria-label="Remove image"><X size={12} /></button>
                </div>
              ) : (
                <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-border-strong px-4 py-6 text-sm text-foreground-muted transition-colors hover:border-accent/50 hover:bg-accent/[0.04] hover:text-foreground">
                  <ImagePlus size={16} /> Upload an image
                  <input type="file" accept="image/*" className="hidden" onChange={(e) => setImage(e.target.files?.[0] || null)} />
                </label>
              )}
            </div>
          </Card>

          {!isCoding && (
            <Card className="animate-slide-up">
              <CardHeader title="Answer options" description="Click the circle to mark the correct answer" icon={CheckCircle2} />
              <div className="mt-4 space-y-2.5">
                {options.map((o, i) => (
                  <div key={i} className="group flex items-center gap-2.5">
                    <button type="button" onClick={() => setCorrect(i)} aria-label={`Mark option ${i + 1} correct`}
                      className={cn("flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg border font-mono text-xs transition-all",
                        correct === i ? "border-emerald-500 bg-emerald-500 text-white" : "border-border-strong text-foreground-muted hover:border-emerald-500/50")}>
                      {correct === i ? <Check size={15} /> : String.fromCharCode(65 + i)}
                    </button>
                    <input className="input-field h-10 flex-1" placeholder={`Option ${String.fromCharCode(65 + i)}`} value={o}
                      onChange={(e) => setOptions((os) => os.map((x, j) => (j === i ? e.target.value : x)))} />
                    {options.length > 2 && (
                      <button type="button" onClick={() => { setOptions((os) => os.filter((_, j) => j !== i)); if (correct === i) setCorrect(null); else if (correct > i) setCorrect(correct - 1); }}
                        className="rounded-lg p-2 text-foreground-subtle opacity-0 transition-all hover:bg-red-500/10 hover:text-red-400 group-hover:opacity-100" aria-label="Remove option"><Trash2 size={14} /></button>
                    )}
                  </div>
                ))}
                {options.length < 8 && <Button type="button" size="sm" variant="ghost" icon={Plus} onClick={() => setOptions((o) => [...o, ""])}>Add option</Button>}
              </div>
              <Textarea wrapperClassName="mt-4" label="Explanation" rows={3} value={form.explanation} onChange={set("explanation")} placeholder="Shown to reviewers" />
            </Card>
          )}
        </div>

        {isCoding && (
          <div className="space-y-6">
            <Card className="animate-slide-up xl:sticky xl:top-20">
              <CardHeader title="Test cases" description={`${cases.filter((c) => !c.hidden).length} sample · ${cases.filter((c) => c.hidden).length} hidden`} icon={FlaskConical}
                action={<Button type="button" size="xs" variant="secondary" icon={Plus} onClick={() => setCases((c) => [...c, emptyCase(true)])}>Add</Button>} />
              <div className="mt-4 max-h-[52vh] space-y-3 overflow-y-auto pr-1">
                <AnimatePresence initial={false}>
                  {cases.map((c, i) => {
                    const vr = verify?.cases?.[i];
                    return (
                      <motion.div key={i} layout initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, height: 0 }}
                        className={cn("rounded-xl border p-3", vr ? (vr.passed ? "border-emerald-500/30" : "border-red-500/30") : "border-border")}>
                        <div className="mb-2 flex items-center gap-2">
                          <span className="font-mono text-xs text-foreground-muted">#{i + 1}</span>
                          {vr && (vr.passed ? <CheckCircle2 size={13} className="text-emerald-400" /> : <XCircle size={13} className="text-red-400" />)}
                          <button type="button" onClick={() => setCase(i, { hidden: !c.hidden })}
                            className={cn("ml-auto flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium transition-colors", c.hidden ? "bg-violet-500/10 text-violet-400" : "bg-sky-500/10 text-sky-400")}>
                            {c.hidden ? <EyeOff size={11} /> : <Eye size={11} />} {c.hidden ? "Hidden" : "Sample"}
                          </button>
                          {cases.length > 1 && (
                            <button type="button" onClick={() => { setCases((cs) => cs.filter((_, j) => j !== i)); setVerify(null); }} className="rounded p-1 text-foreground-subtle hover:text-red-400" aria-label="Remove test case"><Trash2 size={12} /></button>
                          )}
                        </div>
                        <div className="grid grid-cols-2 gap-2">
                          <textarea className="input-field min-h-[64px] resize-y px-2.5 py-2 font-mono text-[12px]" placeholder="stdin" value={c.input} onChange={(e) => setCase(i, { input: e.target.value })} spellCheck={false} />
                          <textarea className="input-field min-h-[64px] resize-y px-2.5 py-2 font-mono text-[12px]" placeholder="expected stdout" value={c.expected_output} onChange={(e) => setCase(i, { expected_output: e.target.value })} spellCheck={false} />
                        </div>
                        {vr && !vr.passed && vr.actual != null && (
                          <p className="mt-2 truncate font-mono text-[11px] text-red-300">got: {vr.actual || "(empty)"} {vr.status !== "wrong_answer" && `· ${vr.status.replace(/_/g, " ")}`}</p>
                        )}
                      </motion.div>
                    );
                  })}
                </AnimatePresence>
              </div>

              <div className="mt-5 border-t border-border pt-4">
                <button type="button" onClick={() => setRef((r) => ({ ...r, open: !r.open, code: r.code || TEMPLATES[r.language] }))}
                  className="flex w-full items-center gap-2 text-left text-[13px] font-medium text-foreground">
                  <Wand2 size={14} className="text-accent" /> Reference solution
                  <span className="ml-auto text-xs font-normal text-foreground-subtle">{ref.open ? "Hide" : "Verify your test cases"}</span>
                </button>
                <AnimatePresence>
                  {ref.open && (
                    <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
                      <div className="space-y-3 pt-3">
                        <select className="input-field h-9 text-xs" value={ref.language}
                          onChange={(e) => setRef((r) => ({ ...r, language: e.target.value, code: r.code === TEMPLATES[r.language] || !r.code ? TEMPLATES[e.target.value] : r.code }))}>
                          {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
                        </select>
                        <textarea className="input-field min-h-[160px] font-mono text-[12px] leading-relaxed" spellCheck={false} value={ref.code} onChange={(e) => setRef((r) => ({ ...r, code: e.target.value }))} />
                        <div className="flex gap-2">
                          <Button type="button" size="sm" variant="secondary" icon={Wand2} loading={verifying} onClick={() => runReference(true)} className="flex-1">Fill outputs</Button>
                          <Button type="button" size="sm" variant="success" icon={FlaskConical} loading={verifying} onClick={() => runReference(false)} className="flex-1">Verify</Button>
                        </div>
                        {verify && (
                          <div className={cn("rounded-lg border px-3 py-2 text-xs", verify.status === "accepted" ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" : "border-red-500/30 bg-red-500/10 text-red-400")}>
                            {verify.status === "accepted" ? `All ${verify.total} test cases pass with your reference solution.` : verify.passed != null ? `${verify.passed}/${verify.total} passed — ${verify.status.replace(/_/g, " ")}` : verify.status.replace(/_/g, " ")}
                            {verify.compile_output && <pre className="mt-2 max-h-28 overflow-auto font-mono text-[11px]">{verify.compile_output}</pre>}
                          </div>
                        )}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </Card>
          </div>
        )}
      </form>
    </DashboardLayout>
  );
}
