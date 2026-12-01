import { cn } from "../../lib/cn";

const variants = {
  text: "h-4 w-full rounded-md",
  card: "h-32 w-full rounded-2xl",
  "stat-card": "h-24 w-full rounded-2xl",
  "table-row": "h-12 w-full rounded-lg",
  avatar: "h-10 w-10 rounded-full",
  image: "h-48 w-full rounded-xl",
  badge: "h-5 w-16 rounded-full",
};

export function Skeleton({ variant = "text", width, height, className = "" }) {
  return <div className={cn("shimmer animate-pulse", variants[variant] || variants.text, width, height, className)} aria-hidden="true" />;
}

export function CardSkeleton() {
  return (
    <div className="card space-y-4 p-5">
      <div className="flex items-center justify-between">
        <Skeleton width="w-24" />
        <Skeleton variant="avatar" className="h-8 w-8 rounded-lg" />
      </div>
      <Skeleton width="w-20" height="h-8" />
      <Skeleton width="w-32" height="h-3" />
    </div>
  );
}

export function TableSkeleton({ rows = 5 }) {
  return (
    <div className="space-y-2">
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} variant="table-row" className="opacity-[var(--o)]" />
      ))}
    </div>
  );
}

export function PageSkeleton() {
  return (
    <div className="w-full max-w-6xl space-y-6 p-6 animate-fade-in">
      <div className="space-y-2">
        <Skeleton width="w-48" height="h-7" />
        <Skeleton width="w-72" height="h-4" />
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
      <Skeleton variant="card" height="h-72" />
    </div>
  );
}
