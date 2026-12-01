import { useRef } from "react";
import { cn } from "../../lib/cn";

/** 3D perspective tilt with a moving glare. Wrap any card. */
export default function Tilt({ children, className, max = 8, scale = 1.015, glare = true, as: Comp = "div", ...rest }) {
  const el = useRef();
  const frame = useRef();
  const fine = typeof window !== "undefined" && window.matchMedia?.("(hover: hover) and (pointer: fine)").matches;
  const onMove = (e) => {
    if (!fine || !el.current) return;
    const r = el.current.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width;
    const y = (e.clientY - r.top) / r.height;
    cancelAnimationFrame(frame.current);
    frame.current = requestAnimationFrame(() => {
      if (!el.current) return;
      el.current.style.transform = `perspective(900px) rotateX(${(0.5 - y) * max}deg) rotateY(${(x - 0.5) * max}deg) scale3d(${scale},${scale},1)`;
      el.current.style.setProperty("--gx", `${x * 100}%`);
      el.current.style.setProperty("--gy", `${y * 100}%`);
    });
    rest.onMouseMove?.(e);
  };
  const onLeave = (e) => {
    cancelAnimationFrame(frame.current);
    if (el.current) el.current.style.transform = "";
    rest.onMouseLeave?.(e);
  };
  return (
    <Comp {...rest} ref={el} onMouseMove={onMove} onMouseLeave={onLeave}
      className={cn("tilt relative will-change-transform [transform-style:preserve-3d]", glare && "tilt-glare", className)}>
      {children}
    </Comp>
  );
}
