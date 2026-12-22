import { useLayoutEffect, useRef, useState } from "react";
import { motion, useMotionValueEvent, useReducedMotion, useScroll, useTransform } from "framer-motion";
import { Video } from "lucide-react";
import { useMediaQuery } from "../art/Motion";
import { cn } from "../../lib/cn";

/* ───────── panel visuals: what each screen holds, with no invented people, scores or times ───────── */

function Frame({ title, children }) {
  return (
    <div className="overflow-hidden rounded-md border border-border-strong bg-surface">
      <p className="border-b border-border px-3 py-2 text-[11px] font-medium text-foreground">{title}</p>
      {children}
    </div>
  );
}

function Rows({ rows }) {
  return (
    <dl className="divide-y divide-border text-xs">
      {rows.map(([name, text, accent]) => (
        <div key={name} className="grid grid-cols-[7rem_1fr] items-baseline gap-3 px-3 py-2.5">
          <dt className={cn("font-medium", accent ? "text-accent" : "text-foreground")}>{name}</dt>
          <dd className="text-foreground-muted">{text}</dd>
        </div>
      ))}
    </dl>
  );
}

const QuestionVisual = () => (
  <Frame title="A coding question">
    <Rows rows={[
      ["Statement", "Typed in, or imported from a link"],
      ["Sample cases", "The candidate can see and run these"],
      ["Hidden cases", "Only judged on submit", true],
      ["Points", "You set how much it counts"],
    ]} />
  </Frame>
);

const InviteVisual = () => (
  <Frame title="Sending an exam">
    <Rows rows={[
      ["Albus ID", "Look the student up, then send from their profile"],
      ["Or a list", "Paste names, IDs and email addresses"],
      ["Student", "Finds the exam on their dashboard", true],
    ]} />
  </Frame>
);

function RoomVisual() {
  return (
    <Frame title="The exam room">
      <div className="grid grid-cols-[1fr_7.5rem] gap-3 p-3">
        <div className="space-y-1.5 font-mono text-[11px] leading-5 text-foreground-muted">
          <p><span className="text-accent">def</span> main():</p>
          <p className="pl-4">data = sys.stdin.read()</p>
          <p className="pl-4 text-foreground-subtle"># the candidate's code</p>
        </div>
        <div className="grid aspect-[4/3] place-items-center rounded-[4px] border border-border-strong bg-surface-sunken text-foreground-subtle">
          <Video size={18} aria-hidden="true" />
        </div>
      </div>
      <p className="border-t border-border px-3 py-2.5 text-xs text-foreground-muted">Editor, webcam view and a timer kept by the server.</p>
    </Frame>
  );
}

const JudgeVisual = () => (
  <Frame title="What a case can come back as">
    <Rows rows={[
      ["Accepted", "The output matches"],
      ["Wrong answer", "It ran, but the output differs"],
      ["Time limit", "It ran for more than 5 seconds"],
      ["Runtime error", "The program crashed"],
    ]} />
  </Frame>
);

const ScoreVisual = () => (
  <Frame title="One row per candidate">
    <Rows rows={[
      ["Score", "Highest first"],
      ["Time taken", "From start to submit"],
      ["Warnings", "Tab switches and time out of frame", true],
      ["Answers", "The verdict for every question"],
    ]} />
  </Frame>
);

export const STEPS = [
  {
    node: "Company",
    title: "Write the questions",
    body: "Coding questions take sample cases and hidden cases. Multiple choice takes an answer key. You can pull a problem in from a URL instead of typing it out.",
    Visual: QuestionVisual,
  },
  {
    node: "Invite",
    title: "Send the exam",
    body: "Bundle questions into an exam, set the duration and email candidates a link. If a student has an Albus ID, search it, open the profile and send from there.",
    Visual: InviteVisual,
  },
  {
    node: "Student",
    title: "Sit the exam",
    body: "The candidate opens the link, turns on the webcam and codes in the browser. The timer runs on the server, so refreshing the page doesn't reset it.",
    Visual: RoomVisual,
  },
  {
    node: "Judge",
    title: "Judge the code",
    body: "On submit, the code runs again against hidden cases in a sandbox with 5 seconds, 256 MB and no network. The candidate sees pass or fail, never the input.",
    Visual: JudgeVisual,
  },
  {
    node: "Score",
    title: "Read the results",
    body: "Scores appear when candidates submit. Each session keeps a log of tab switches and time out of frame, so you can see what happened before you rank anyone.",
    Visual: ScoreVisual,
  },
];

/* ───────── shared pieces ───────── */

function Rail({ progress, active, onPick }) {
  return (
    <div className="relative">
      <div className="absolute left-[10%] right-[10%] top-[15px] h-px bg-border-strong" />
      <motion.div className="absolute left-[10%] right-[10%] top-[15px] h-px origin-left bg-accent" style={{ scaleX: progress }} />
      <ol className="relative grid grid-cols-5">
        {STEPS.map((s, i) => (
          <li key={s.node} className="flex justify-center">
            <button
              type="button"
              onClick={() => onPick(i)}
              aria-current={i === active ? "step" : undefined}
              aria-label={`Step ${i + 1}: ${s.title}`}
              className="group/dot flex flex-col items-center gap-2 rounded-md px-1 outline-none"
            >
              <span
                className={cn(
                  "grid h-[30px] w-[30px] place-items-center rounded-md border font-mono text-xs tabular-nums",
                  "transition-[background-color,border-color,color,transform] duration-200 ease-out",
                  "[@media(hover:hover)]:group-hover/dot:-translate-y-0.5 group-active/dot:scale-95",
                  i === active
                    ? "border-accent bg-accent text-accent-foreground"
                    : i < active
                      ? "border-accent bg-surface text-accent"
                      : "border-border-strong bg-surface text-foreground-muted"
                )}
              >
                {i + 1}
              </span>
              <span className={cn("text-xs transition-colors duration-200", i === active ? "text-foreground" : "text-foreground-subtle")}>{s.node}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Panel({ step, i, active, className }) {
  const { title, body, Visual } = step;
  return (
    <li
      className={cn(
        "group/panel flex shrink-0 flex-col rounded-lg border bg-surface-raised p-6 sm:p-7",
        "transition-[border-color,transform,box-shadow] duration-300 ease-out",
        "[@media(hover:hover)]:hover:-translate-y-1 [@media(hover:hover)]:hover:shadow-elevated-lg",
        active ? "border-border-strong" : "border-border",
        className
      )}
    >
      <div className="flex items-baseline gap-3">
        <span className={cn("font-display text-4xl tabular-nums transition-colors duration-300", active ? "text-accent" : "text-foreground-subtle")}>
          {String(i + 1).padStart(2, "0")}
        </span>
        <h3 className="text-xl font-semibold text-foreground">{title}</h3>
      </div>
      <p className="mt-3 max-w-[46ch] text-[15px] leading-relaxed text-foreground-muted">{body}</p>
      <div className="mt-6 transition-transform duration-500 ease-out [@media(hover:hover)]:group-hover/panel:scale-[1.015]">
        <Visual />
      </div>
    </li>
  );
}

function Heading({ active }) {
  return (
    <div className="flex items-end justify-between gap-6">
      <h2 className="text-3xl text-foreground sm:text-4xl">How an exam runs</h2>
      <p className="shrink-0 whitespace-nowrap font-mono text-sm tabular-nums text-foreground-subtle" aria-hidden="true">
        <span className="text-foreground">{String(active + 1).padStart(2, "0")}</span> / {String(STEPS.length).padStart(2, "0")}
      </p>
    </div>
  );
}

/* ───────── desktop: vertical scroll drives a horizontal track ───────── */

function Pinned() {
  const outer = useRef(null);
  const track = useRef(null);
  const shift = useRef(0);
  const [, force] = useState(0);
  const [active, setActive] = useState(0);

  useLayoutEffect(() => {
    const measure = () => {
      if (!track.current) return;
      shift.current = Math.max(0, track.current.scrollWidth - window.innerWidth);
      force((n) => n + 1);
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(track.current);
    window.addEventListener("resize", measure);
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, []);

  const { scrollYProgress } = useScroll({ target: outer, offset: ["start start", "end end"] });
  const transform = useTransform(scrollYProgress, (p) => `translate3d(${-p * shift.current}px,0,0)`);
  useMotionValueEvent(scrollYProgress, "change", (p) => {
    const i = Math.min(STEPS.length - 1, Math.round(p * (STEPS.length - 1)));
    setActive((a) => (a === i ? a : i));
  });

  const pick = (i) => {
    const el = outer.current;
    const top = el.getBoundingClientRect().top + window.scrollY;
    const range = el.offsetHeight - window.innerHeight;
    window.scrollTo({ top: top + (range * i) / (STEPS.length - 1), behavior: "smooth" });
  };

  return (
    <section id="how" ref={outer} className="relative border-t border-border" style={{ height: `${STEPS.length * 80}vh` }}>
      <div className="sticky top-0 flex h-[100dvh] flex-col overflow-hidden pt-14">
        <div className="mx-auto w-full max-w-6xl px-6 pt-8">
          <Heading active={active} />
          <div className="mt-6">
            <Rail progress={scrollYProgress} active={active} onPick={pick} />
          </div>
        </div>
        <div className="flex min-h-0 flex-1 items-center">
          <motion.ol
            ref={track}
            style={{ transform }}
            className="flex items-stretch gap-6 pl-[max(1.5rem,calc((100vw-72rem)/2+1.5rem))] pr-[12vw] will-change-transform"
          >
            {STEPS.map((s, i) => (
              <Panel key={s.node} step={s} i={i} active={i === active} className="w-[min(32rem,42vw)]" />
            ))}
          </motion.ol>
        </div>
      </div>
    </section>
  );
}

/* ───────── touch, small screens, reduced motion: native horizontal swipe ───────── */

function Swipe() {
  const reduce = useReducedMotion();
  const scroller = useRef(null);
  const { scrollXProgress } = useScroll({ container: scroller });
  const [active, setActive] = useState(0);
  useMotionValueEvent(scrollXProgress, "change", (p) => setActive(Math.min(STEPS.length - 1, Math.round(p * (STEPS.length - 1)))));

  const pick = (i) => {
    const el = scroller.current?.children[i];
    el?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", inline: "start", block: "nearest" });
  };

  return (
    <section id="how" className="scroll-mt-20 border-t border-border py-16">
      <div className="mx-auto max-w-6xl px-6">
        <Heading active={active} />
        <div className="mt-6">
          <Rail progress={scrollXProgress} active={active} onPick={pick} />
        </div>
      </div>
      <ol
        ref={scroller}
        tabIndex={0}
        aria-label="Exam steps, scroll sideways"
        className="mt-8 flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-px-6 px-6 pb-4 scrollbar-none outline-none"
      >
        {STEPS.map((s, i) => (
          <Panel key={s.node} step={s} i={i} active={i === active} className="w-[min(30rem,86vw)] snap-start" />
        ))}
      </ol>
    </section>
  );
}

export default function HowItRuns() {
  const reduce = useReducedMotion();
  const wide = useMediaQuery("(min-width: 1024px) and (min-height: 680px)");
  return wide && !reduce ? <Pinned /> : <Swipe />;
}
