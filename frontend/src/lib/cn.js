export function cn(...parts) {
  return parts.flat().filter(Boolean).join(" ");
}

export function errMsg(err, fallback = "Something went wrong") {
  const d = err?.response?.data;
  if (typeof d?.detail === "string") return d.detail;
  if (Array.isArray(d?.detail)) return d.detail.map((x) => x.msg?.replace(/^Value error, /, "")).join(", ");
  if (typeof d?.message === "string") return d.message;
  if (typeof d?.error === "string") return d.error;
  if (typeof d?.error?.message === "string") return d.error.message;
  if (err?.code === "ECONNABORTED") return "The server took too long to respond. Try again.";
  if (typeof navigator !== "undefined" && navigator.onLine === false) return "You're offline. Reconnect and try again.";
  if (err?.message === "Network Error") return "Can't reach the server. It may be waking up — retry in a few seconds.";
  const st = err?.response?.status;
  if (st === 429) return "Too many attempts. Wait a minute and retry.";
  if (st >= 500) return "Server error. Try again shortly.";
  return fallback;
}

export function timeAgo(iso) {
  if (!iso) return "—";
  const d = new Date(iso.endsWith?.("Z") || iso.includes?.("+") ? iso : iso + "Z");
  const s = Math.round((Date.now() - d.getTime()) / 1000);
  if (s < 60) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h}h ago`;
  const days = Math.round(h / 24);
  if (days < 30) return `${days}d ago`;
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso.endsWith?.("Z") || iso.includes?.("+") ? iso : iso + "Z");
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function scoreTone(score) {
  if (score == null) return "muted";
  if (score >= 80) return "success";
  if (score >= 50) return "warning";
  return "danger";
}
