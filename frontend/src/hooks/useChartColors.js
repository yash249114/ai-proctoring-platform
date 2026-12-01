import { useEffect, useState } from "react";
import { useTheme } from "../context/ThemeContext";

const read = (name) => {
  if (typeof window === "undefined") return "0 0 0";
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || "0 0 0";
};

/** Resolved theme colors for SVG charts (SVG attributes can't read CSS variables). */
function compute() {
  const rgb = (v, a = 1) => `rgb(${read(v)} / ${a})`;
  return {
      accent: rgb("--accent"),
      accent2: rgb("--accent-2"),
      accentHover: rgb("--accent-hover"),
      success: rgb("--success"),
      warning: rgb("--warning"),
      danger: rgb("--danger"),
      info: rgb("--info"),
      text: rgb("--foreground-subtle"),
      grid: read("--border"),
      cursor: rgb("--foreground", 0.04),
  };
}

export default function useChartColors() {
  const { theme } = useTheme();
  const [colors, setColors] = useState(compute);
  useEffect(() => {
    const id = requestAnimationFrame(() => setColors(compute()));
    return () => cancelAnimationFrame(id);
  }, [theme]);
  return colors;
}
