import { useCallback, useEffect, useRef, useState } from "react";
import {
  motion,
  useInView,
  useMotionTemplate,
  useMotionValue,
  useReducedMotion,
  useScroll,
  useSpring,
  useTransform,
} from "framer-motion";
import { cn } from "../../lib/cn";

export const EASE_OUT = [0.23, 1, 0.32, 1];

export function useMediaQuery(query) {
  const get = () => typeof window !== "undefined" && window.matchMedia(query).matches;
  const [match, setMatch] = useState(get);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setMatch(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [query]);
  return match;
}

/** Fades and lifts children in once, when they scroll into view. */
export function Reveal({ as = "div", delay = 0, y = 16, className, children, ...rest }) {
  const reduce = useReducedMotion();
  const Comp = motion[as];
  return (
    <Comp
      className={className}
      initial={reduce ? false : { opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.7, ease: EASE_OUT, delay }}
      {...rest}
    >
      {children}
    </Comp>
  );
}

/** Hairline at the bottom of the nav that fills as the page scrolls. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 260, damping: 40, restDelta: 0.001 });
  return (
    <motion.div
      aria-hidden="true"
      className="absolute inset-x-0 -bottom-px h-[2px] origin-left bg-accent"
      style={{ scaleX }}
    />
  );
}

/**
 * Headline whose words rise out of a mask, one after another.
 * `marks` lists words (by index) that get an accent underline drawn after the text lands.
 */
export function SplitHeadline({ text, marks = [], className }) {
  const reduce = useReducedMotion();
  const words = text.split(" ");
  const step = 0.045;
  return (
    <h1 className={className} aria-label={text}>
      {words.map((w, i) => (
        <span key={i} aria-hidden="true" className="inline-block overflow-hidden pb-[0.14em] -mb-[0.14em] align-bottom">
          <motion.span
            className="relative inline-block"
            initial={reduce ? false : { y: "105%" }}
            animate={{ y: "0%" }}
            transition={{ duration: 0.8, ease: EASE_OUT, delay: 0.08 + i * step }}
          >
            {w}
            {marks.includes(i) && (
              <motion.span
                className="absolute inset-x-0 bottom-[0.02em] h-[0.08em] origin-left rounded-full bg-accent"
                initial={reduce ? false : { scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ duration: 0.6, ease: EASE_OUT, delay: 0.5 + words.length * step }}
              />
            )}
          </motion.span>
          {i < words.length - 1 && " "}
        </span>
      ))}
    </h1>
  );
}

/** Card that tilts toward the pointer on spring physics, with a soft light under the cursor. Fine pointers only. */
export function TiltCard({ className, children, max = 5 }) {
  const reduce = useReducedMotion();
  const fine = useMediaQuery("(hover: hover) and (pointer: fine)");
  const on = fine && !reduce;
  const px = useMotionValue(0.5);
  const py = useMotionValue(0.5);
  const spring = { stiffness: 150, damping: 18, mass: 0.6 };
  const rx = useSpring(useTransform(py, [0, 1], [max, -max]), spring);
  const ry = useSpring(useTransform(px, [0, 1], [-max, max]), spring);
  const gx = useTransform(px, (v) => `${v * 100}%`);
  const gy = useTransform(py, (v) => `${v * 100}%`);
  const glare = useMotionTemplate`radial-gradient(420px circle at ${gx} ${gy}, rgb(var(--accent) / 0.08), transparent 55%)`;
  const [hover, setHover] = useState(false);

  const move = (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    px.set((e.clientX - r.left) / r.width);
    py.set((e.clientY - r.top) / r.height);
  };
  const leave = () => {
    px.set(0.5);
    py.set(0.5);
    setHover(false);
  };

  return (
    <div style={{ perspective: 1200 }} className={className}>
      <motion.div
        onPointerMove={on ? move : undefined}
        onPointerEnter={on ? () => setHover(true) : undefined}
        onPointerLeave={on ? leave : undefined}
        style={on ? { rotateX: rx, rotateY: ry, transformStyle: "preserve-3d" } : undefined}
        className="relative"
      >
        {children}
        {on && (
          <motion.div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 rounded-lg transition-opacity duration-300"
            style={{ background: glare, opacity: hover ? 1 : 0 }}
          />
        )}
      </motion.div>
    </div>
  );
}

const POOL = "abcdefghijklmnopqrstuvwxyz0123456789";
const BLANK_ID = "\u2022".repeat(10);

/** The shape of an Albus ID: cells shuffle, then settle on dots, so no invented ID is ever shown. */
export function ScrambleId({ value = BLANK_ID, className }) {
  const reduce = useReducedMotion();
  const ref = useRef(null);
  const seen = useInView(ref, { once: true, margin: "-60px" });
  const [chars, setChars] = useState(() => value.split(""));
  const timer = useRef(null);

  const run = useCallback(() => {
    if (reduce) return;
    clearInterval(timer.current);
    let frame = 0;
    timer.current = setInterval(() => {
      frame += 1;
      setChars(
        value.split("").map((c, i) => (frame > 4 + i * 2 ? c : POOL[(Math.random() * POOL.length) | 0]))
      );
      if (frame > 4 + value.length * 2) clearInterval(timer.current);
    }, 45);
  }, [reduce, value]);

  useEffect(() => {
    if (seen) run();
  }, [seen, run]);
  useEffect(() => () => clearInterval(timer.current), []);

  return (
    <div
      ref={ref}
      tabIndex={0}
      onMouseEnter={run}
      onFocus={run}
      role="img"
      aria-label="An Albus ID: ten letters and digits"
      className={cn("group inline-flex cursor-default gap-1.5 outline-none sm:gap-2", className)}
    >
      {chars.map((c, i) => (
        <span
          key={i}
          aria-hidden="true"
          className={cn(
            "grid h-12 w-9 place-items-center rounded-md border font-mono text-xl tabular-nums sm:h-14 sm:w-11 sm:text-2xl",
            "transition-[border-color,transform] duration-200 ease-out",
            c === value[i] ? "border-border-strong bg-surface-raised text-foreground" : "border-accent/60 bg-accent-muted text-accent",
            "[@media(hover:hover)]:group-hover:-translate-y-0.5"
          )}
          style={{ transitionDelay: `${i * 20}ms` }}
        >
          {c}
        </span>
      ))}
    </div>
  );
}

/** Types `text` out once `start` is true. Returns the visible slice and whether it finished. */
export function useTypewriter(text, start, speed = 16) {
  const reduce = useReducedMotion();
  const [n, setN] = useState(reduce ? text.length : 0);
  useEffect(() => {
    if (!start || reduce) {
      if (reduce) setN(text.length);
      return undefined;
    }
    let i = 0;
    const id = setInterval(() => {
      i += 1;
      setN(i);
      if (i >= text.length) clearInterval(id);
    }, speed);
    return () => clearInterval(id);
  }, [start, reduce, text, speed]);
  return [text.slice(0, n), n >= text.length];
}
