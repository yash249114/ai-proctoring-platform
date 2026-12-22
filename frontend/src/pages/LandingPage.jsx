import { useRef } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { motion, useInView, useReducedMotion, useScroll, useTransform } from "framer-motion";
import MarketingLayout from "../components/layout/MarketingLayout";
import Button from "../components/ui/Button";
import { Reveal, ScrambleId, SplitHeadline, TiltCard, useTypewriter, EASE_OUT } from "../components/art/Motion";
import { JudgePipeline, SessionTimeline } from "../components/art/Diagrams";
import HowItRuns from "../components/landing/HowItRuns";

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

const resultFields = [
  ["Score spread", "Every submitted score, in five bands"],
  ["Pass rate", "The share of candidates at 60% or above"],
  ["Candidate rows", "Score, time taken and warnings for each person"],
  ["Session log", "What the webcam and tab checks recorded"],
];

const CODE = `def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return seen[target - x], i
        seen[x] = i`;

function ExamSample() {
  const ref = useRef(null);
  const seen = useInView(ref, { once: true });
  const [typed, done] = useTypewriter(CODE, seen, 14);
  return (
    <figure ref={ref} className="rounded-lg border border-border-strong bg-surface-raised shadow-elevated-lg">
      <figcaption className="flex items-center justify-between border-b border-border px-4 py-2.5 text-xs text-foreground-muted">
        <span>Two Sum</span>
        <span className="font-mono">Python 3</span>
      </figcaption>
      <div className="grid overflow-x-auto px-4 py-4 font-mono text-[13px] leading-6">
        <pre aria-hidden="true" className="invisible [grid-area:1/1]">{CODE}</pre>
        <pre className="text-foreground [grid-area:1/1]" aria-label="Example solution in Python">
          {typed}
          {!done && <span className="ml-px inline-block h-[1.1em] w-[2px] translate-y-[3px] animate-pulse bg-accent" />}
        </pre>
      </div>
      <p className="border-t border-border px-4 py-3 text-xs text-foreground-muted">Sample cases run while you work. Hidden cases run on submit.</p>
    </figure>
  );
}

function Hero() {
  const reduce = useReducedMotion();
  const ref = useRef(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const cardY = useTransform(scrollYProgress, [0, 1], [0, reduce ? 0 : -60]);
  const textY = useTransform(scrollYProgress, [0, 1], [0, reduce ? 0 : 30]);

  return (
    <section ref={ref} className="relative isolate">
      <div aria-hidden="true" className="bg-dots mask-radial absolute inset-0 -z-10 opacity-80" />
      <div className="mx-auto grid max-w-6xl gap-12 px-6 pb-24 pt-32 lg:grid-cols-[1.1fr_1fr] lg:items-center lg:pt-40">
        <motion.div style={{ y: textY }}>
          <SplitHeadline
            text="Timed coding tests, with a webcam check and a tab log."
            marks={[9, 10]}
            className="text-balance text-4xl leading-[1.08] tracking-[-0.02em] text-foreground sm:text-5xl lg:text-[60px]"
          />
          <Reveal delay={0.45}>
            <p className="mt-6 max-w-xl text-pretty text-lg leading-relaxed text-foreground-muted">
              Write the questions, bundle them into an exam and email candidates a link. Their code runs in a sandbox on our server. You get a score, a ranking, and a record of what went on during the test.
            </p>
          </Reveal>
          <Reveal delay={0.55} className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
            <Button
              to="/company/register"
              size="lg"
              iconRight={ArrowRight}
              className="active:scale-[0.98] [&>svg:last-child]:transition-transform [&>svg:last-child]:duration-200 [@media(hover:hover)]:hover:[&>svg:last-child]:translate-x-0.5"
            >
              Create a company account
            </Button>
            <Link to="/student/register" className="link-sweep text-sm text-foreground">
              I'm a student
            </Link>
          </Reveal>
          <Reveal delay={0.62}>
            <p className="mt-4 text-sm text-foreground-subtle">Company accounts need a work email and an authenticator app.</p>
          </Reveal>
        </motion.div>
        <motion.div
          style={{ y: cardY }}
          initial={reduce ? false : { opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.9, ease: EASE_OUT, delay: 0.2 }}
        >
          <TiltCard>
            <ExamSample />
          </TiltCard>
        </motion.div>
      </div>
    </section>
  );
}

export default function LandingPage() {
  return (
    <MarketingLayout>
      <Hero />

      <HowItRuns />

      <section id="judge" className="scroll-mt-20 border-t border-border bg-surface-overlay/50">
        <div className="mx-auto max-w-6xl px-6 py-24">
          <div className="grid gap-10 lg:grid-cols-[1fr_1fr]">
            <Reveal>
              <h2 className="text-3xl text-foreground sm:text-4xl">The code judge</h2>
              <p className="mt-4 max-w-md text-pretty leading-relaxed text-foreground-muted">
                Candidates run their code against the sample cases while they work. On submit, Albus judges it again against hidden cases. They see pass or fail for those, never the input. Trailing spaces and line endings don't fail a correct answer.
              </p>
            </Reveal>
            <Reveal delay={0.08} className="self-end">
              <p className="mb-3 text-xs font-medium uppercase tracking-wider text-foreground-subtle">Supported languages</p>
              <ul className="flex flex-wrap gap-2" aria-label="Supported languages">
                {runtimes.map(([n, v]) => (
                  <li
                    key={n}
                    className="group/chip flex items-baseline gap-2 rounded-md border border-border-strong bg-surface-raised px-3 py-2 transition-[border-color,transform] duration-200 ease-out [@media(hover:hover)]:hover:-translate-y-0.5 [@media(hover:hover)]:hover:border-accent/60"
                  >
                    <span className="text-sm font-medium text-foreground">{n}</span>
                    <span className="font-mono text-xs text-foreground-muted transition-colors duration-200 group-hover/chip:text-accent">{v}</span>
                  </li>
                ))}
              </ul>
            </Reveal>
          </div>
          <Reveal delay={0.1} className="mt-14">
            <JudgePipeline />
          </Reveal>
        </div>
      </section>

      <section id="proctoring" className="scroll-mt-20 border-t border-border">
        <div className="mx-auto max-w-6xl px-6 py-24">
          <div className="grid gap-10 lg:grid-cols-[1fr_2fr]">
            <Reveal>
              <h2 className="text-3xl text-foreground sm:text-4xl">What gets logged</h2>
              <p className="mt-4 max-w-xs text-pretty leading-relaxed text-foreground-muted">Every event has a timestamp and a severity, so a reviewer can open a session and check it.</p>
            </Reveal>
            <dl className="grid gap-x-8 gap-y-6 sm:grid-cols-2">
              {signals.map(([t, d], i) => (
                <Reveal key={t} delay={0.05 * i} className="group/sig relative border-t border-border-strong pt-3">
                  <span
                    aria-hidden="true"
                    className="absolute inset-x-0 -top-px h-px origin-left scale-x-0 bg-accent transition-transform duration-500 ease-out group-hover/sig:scale-x-100"
                  />
                  <dt className="font-semibold text-foreground">{t}</dt>
                  <dd className="mt-1 text-sm leading-relaxed text-foreground-muted">{d}</dd>
                </Reveal>
              ))}
            </dl>
          </div>
          <Reveal delay={0.1} className="mt-16">
            <SessionTimeline />
          </Reveal>
        </div>
      </section>

      <section className="border-t border-border">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-6 py-24 lg:grid-cols-[1fr_1.1fr]">
          <Reveal>
            <h2 className="text-3xl text-foreground sm:text-4xl">What the company sees</h2>
            <p className="mt-4 max-w-md text-pretty leading-relaxed text-foreground-muted">
              Every exam gets its own page with the score spread, pass rate and a row per candidate. Open a row to see the session log next to the answers.
            </p>
          </Reveal>
          <Reveal delay={0.1}>
            <dl className="divide-y divide-border rounded-lg border border-border-strong bg-surface-raised">
              {resultFields.map(([t, d]) => (
                <div key={t} className="grid gap-1 px-5 py-4 transition-colors duration-200 hover:bg-surface-overlay sm:grid-cols-[9rem_1fr] sm:gap-4">
                  <dt className="text-sm font-semibold text-foreground">{t}</dt>
                  <dd className="text-sm text-foreground-muted">{d}</dd>
                </div>
              ))}
            </dl>
          </Reveal>
        </div>
      </section>

      <section className="border-t border-border bg-surface-overlay/50">
        <div className="mx-auto grid max-w-6xl gap-12 px-6 py-24 lg:grid-cols-[1.1fr_1fr] lg:items-center">
          <Reveal>
            <h2 className="max-w-2xl text-3xl text-foreground sm:text-4xl">Students get an Albus ID</h2>
            <p className="mt-4 max-w-2xl text-pretty leading-relaxed text-foreground-muted">
              It is ten characters, letters and digits, issued when the student signs up. It stays with the account until the account is deleted, and nobody else is ever given the same one. Companies search by ID, open the profile and send an exam by email.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
              <Button to="/student/register" variant="secondary" className="active:scale-[0.98]">Get your Albus ID</Button>
              <Link to="/company/register" className="link-sweep text-sm text-foreground">
                Hiring? Start here
              </Link>
            </div>
          </Reveal>
          <Reveal delay={0.1} className="lg:justify-self-end">
            <ScrambleId />
            <p className="mt-3 text-xs text-foreground-subtle">Ten letters and digits. Yours is issued when you sign up.</p>
          </Reveal>
        </div>
      </section>
    </MarketingLayout>
  );
}
