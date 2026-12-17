import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import { DashboardMock } from "../components/art/Art";
import { Drift, HorizontalStory, IdSearchDemo, LogTimeline, Reveal, ScrollProgress } from "../components/landing/Scroll";

const runtimes = [
  ["Python", "3.x"],
  ["JavaScript", "Node 20+"],
  ["Java", "17"],
  ["C++", "17, -O2"],
  ["C", "17, -O2"],
];

const signals = [
  ["Webcam", "Counts how long the face is out of frame."],
  ["Focus", "Records tab switches and window blur."],
  ["Timer", "Runs on the server, so refreshing the page doesn't reset it."],
  ["AI review", "Optional hints and a complexity estimate on submitted code."],
];

function ExamSample() {
  return (
    <figure className="rounded-lg border border-border-strong bg-surface-raised shadow-elevated-lg transition-transform duration-500 hover:-translate-y-1">
      <figcaption className="flex items-center justify-between border-b border-border px-4 py-2.5 text-xs text-foreground-muted">
        <span>Question 2 of 5 · Two Sum</span>
        <span className="font-mono tabular-nums">38:12 left</span>
      </figcaption>
      <pre className="overflow-x-auto px-4 py-4 font-mono text-[13px] leading-6 text-foreground">
        {["def two_sum(nums, target):", "    seen = {}", "    for i, x in enumerate(nums):", "        if target - x in seen:", "            return seen[target - x], i", "        seen[x] = i"].map((l, i) => (
          <span key={i} className="code-line block" style={{ animationDelay: `${300 + i * 140}ms` }}>{l}{"\n"}</span>
        ))}
      </pre>
      <div className="border-t border-border px-4 py-3 text-xs">
        <p className="text-foreground-muted">Sample cases: <span className="font-medium text-success">3 of 3 passed</span>. Hidden cases run on submit.</p>
      </div>
      <p className="border-t border-border px-4 py-2 text-[11px] text-foreground-subtle">Example screen, not a real candidate.</p>
    </figure>
  );
}

export default function LandingPage() {
  return (
    <MarketingLayout>
      <ScrollProgress />
      <section className="mx-auto grid max-w-6xl gap-12 px-6 pb-24 pt-32 lg:grid-cols-[1.1fr_1fr] lg:items-center lg:pt-40">
        <div>
          <Reveal as="h1" className="text-4xl leading-[1.1] text-foreground sm:text-5xl lg:text-[56px]">
            Timed coding tests, with a webcam check and a tab log.
          </Reveal>
          <Reveal delay={0.12} as="p" className="mt-6 max-w-xl text-lg leading-relaxed text-foreground-muted">
            Write the questions, bundle them into an exam and email candidates a link. Their code runs in a sandbox on our server. You get a score, a ranking, and a record of what went on during the test.
          </Reveal>
          <Reveal delay={0.24} className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
            <Button to="/company/register" size="lg" iconRight={ArrowRight}>Create a company account</Button>
            <Link to="/student/register" className="link-underline text-sm text-foreground hover:text-accent">I'm a student</Link>
          </Reveal>
          <Reveal delay={0.32} as="p" className="mt-4 text-sm text-foreground-subtle">Company accounts need a work email and an authenticator app.</Reveal>
        </div>
        <Drift by={36}><ExamSample /></Drift>
      </section>

      <HorizontalStory id="how" />

      <section id="judge" className="scroll-mt-20 border-t border-border bg-surface-overlay/50">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-24 lg:grid-cols-2">
          <Reveal>
            <h2 className="text-3xl text-foreground sm:text-4xl">The code judge</h2>
            <p className="mt-4 max-w-md leading-relaxed text-foreground-muted">
              Candidates run their code against the sample cases while they work. On submit, Albus judges it again against hidden cases. They see pass or fail for those, never the input. Trailing spaces and line endings don't fail a correct answer.
            </p>
            <p className="mt-4 max-w-md leading-relaxed text-foreground-muted">Each run gets 5 seconds, 256 MB of memory and no network.</p>
          </Reveal>
          <Reveal delay={0.1} as="div">
            <table className="w-full self-start text-left text-sm">
              <caption className="sr-only">Supported languages</caption>
              <thead>
                <tr className="border-b border-border-strong text-xs uppercase tracking-wider text-foreground-subtle">
                  <th className="py-2 font-medium">Language</th>
                  <th className="py-2 font-medium">Version</th>
                </tr>
              </thead>
              <tbody>
                {runtimes.map(([n, v]) => (
                  <tr key={n} className="row-hover border-b border-border">
                    <td className="py-3 font-medium text-foreground">{n}</td>
                    <td className="py-3 font-mono text-foreground-muted">{v}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Reveal>
        </div>
      </section>

      <section id="proctoring" className="scroll-mt-20 border-t border-border">
        <div className="mx-auto grid max-w-6xl items-start gap-12 px-6 py-24 lg:grid-cols-[1fr_1.1fr]">
          <Reveal>
            <h2 className="text-3xl text-foreground sm:text-4xl">What gets logged</h2>
            <p className="mt-4 max-w-sm leading-relaxed text-foreground-muted">Every event has a timestamp and a severity, so a reviewer can open a session and check it.</p>
            <dl className="mt-8 grid gap-x-8 gap-y-6 sm:grid-cols-2">
              {signals.map(([t, d]) => (
                <div key={t} className="border-t border-border-strong pt-3">
                  <dt className="font-semibold text-foreground">{t}</dt>
                  <dd className="mt-1 text-sm leading-relaxed text-foreground-muted">{d}</dd>
                </div>
              ))}
            </dl>
          </Reveal>
          <LogTimeline />
        </div>
      </section>

      <section className="border-t border-border bg-surface-overlay/50">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-6 py-24 lg:grid-cols-[1fr_1.1fr]">
          <Reveal>
            <h2 className="text-3xl text-foreground sm:text-4xl">What the company sees</h2>
            <p className="mt-4 max-w-md leading-relaxed text-foreground-muted">
              Every exam gets its own page with the score spread, pass rate and a row per candidate. Open a row to see the session log next to the answers.
            </p>
          </Reveal>
          <Reveal delay={0.1}><DashboardMock /></Reveal>
        </div>
      </section>

      <section className="border-t border-border">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-6 py-24 lg:grid-cols-[1fr_1fr]">
          <Reveal>
            <h2 className="text-3xl text-foreground sm:text-4xl">Students get an Albus ID</h2>
            <p className="mt-4 max-w-md leading-relaxed text-foreground-muted">
              It is ten characters, letters and digits, issued when the student signs up. It stays with the account until the account is deleted, and nobody else is ever given the same one. Companies search by ID, open the profile and send an exam by email.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
              <Button to="/student/register" variant="secondary">Get your Albus ID</Button>
              <Link to="/company/register" className="link-underline text-sm text-foreground hover:text-accent">Hiring? Start here</Link>
            </div>
          </Reveal>
          <Reveal delay={0.1}><IdSearchDemo /></Reveal>
        </div>
      </section>
    </MarketingLayout>
  );
}
