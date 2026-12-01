import { Fragment, useMemo, useState } from "react";
import { ChevronDown, ChevronUp, ChevronLeft, ChevronRight, Search, ChevronsUpDown } from "lucide-react";
import EmptyState from "./EmptyState";
import { TableSkeleton } from "./Skeleton";
import { cn } from "../../lib/cn";

export default function DataTable({
  columns,
  data,
  keyField = "id",
  searchable = false,
  searchPlaceholder = "Search...",
  sortable = false,
  paginated = false,
  pageSize = 10,
  onRowClick,
  loading = false,
  emptyIcon,
  emptyTitle = "No data",
  emptyDescription = "",
  emptyAction,
  renderExpanded,
  expandedRow,
  onToggleExpand,
  toolbar,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [sortKey, setSortKey] = useState(null);
  const [sortDir, setSortDir] = useState("asc");
  const [page, setPage] = useState(1);

  const filtered = useMemo(() => {
    if (!searchable || !searchQuery) return data || [];
    const q = searchQuery.toLowerCase();
    return (data || []).filter((row) =>
      columns.some((col) => String(col.accessor ? row[col.accessor] ?? "" : "").toLowerCase().includes(q))
    );
  }, [data, searchQuery, columns, searchable]);

  const sorted = useMemo(() => {
    if (!sortable || !sortKey) return filtered;
    return [...filtered].sort((a, b) => {
      const av = a[sortKey], bv = b[sortKey];
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === "string") return sortDir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
      return sortDir === "asc" ? av - bv : bv - av;
    });
  }, [filtered, sortKey, sortDir, sortable]);

  const totalPages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const current = Math.min(page, totalPages);
  const paged = paginated ? sorted.slice((current - 1) * pageSize, current * pageSize) : sorted;

  const handleSort = (key) => {
    if (!sortable) return;
    if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortKey(key); setSortDir("asc"); }
  };

  if (loading) return <TableSkeleton rows={Math.min(pageSize, 6)} />;
  if (!data || data.length === 0)
    return <EmptyState icon={emptyIcon} title={emptyTitle} description={emptyDescription} action={emptyAction} />;

  const expandable = !!renderExpanded;

  return (
    <div className="space-y-3">
      {(searchable || toolbar) && (
        <div className="flex flex-wrap items-center gap-3">
          {searchable && (
            <div className="group relative w-full max-w-xs">
              <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-foreground-subtle transition-colors group-focus-within:text-accent" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => { setSearchQuery(e.target.value); setPage(1); }}
                placeholder={searchPlaceholder}
                aria-label="Search table"
                className="input-field h-9 pl-9 text-[13px]"
              />
            </div>
          )}
          {toolbar && <div className="ml-auto flex items-center gap-2">{toolbar}</div>}
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-border" role="region" aria-label="Data table">
        <table className="w-full text-left" role="grid">
          <thead>
            <tr className="border-b border-border bg-foreground/[0.02]">
              {columns.map((col) => {
                const canSort = sortable && col.accessor;
                return (
                  <th
                    key={col.accessor || col.header}
                    scope="col"
                    onClick={() => canSort && handleSort(col.accessor)}
                    aria-sort={sortKey === col.accessor ? (sortDir === "asc" ? "ascending" : "descending") : "none"}
                    className={cn(
                      "whitespace-nowrap px-4 py-2.5 text-[11px] font-medium uppercase tracking-wider text-foreground-subtle",
                      canSort && "cursor-pointer select-none hover:text-foreground",
                      col.align === "right" && "text-right",
                      col.headerClassName
                    )}
                  >
                    <span className={cn("inline-flex items-center gap-1", col.align === "right" && "flex-row-reverse")}>
                      {col.header}
                      {canSort &&
                        (sortKey === col.accessor ? (sortDir === "asc" ? <ChevronUp size={12} /> : <ChevronDown size={12} />) : <ChevronsUpDown size={12} className="opacity-40" />)}
                    </span>
                  </th>
                );
              })}
              {expandable && <th className="w-10 px-4 py-2.5" scope="col"><span className="sr-only">Expand</span></th>}
            </tr>
          </thead>
          <tbody>
            {paged.map((row, i) => {
              const rowKey = row[keyField] ?? i;
              const isExpanded = expandedRow === rowKey;
              return (
                <Fragment key={rowKey}>
                  <tr
                    onClick={() => {
                      onRowClick?.(row);
                      if (expandable) onToggleExpand?.(isExpanded ? null : rowKey);
                    }}
                    className={cn(
                      "group border-b border-border transition-colors last:border-0",
                      (onRowClick || expandable) && "cursor-pointer",
                      "hover:bg-foreground/[0.025]",
                      isExpanded && "bg-foreground/[0.03]"
                    )}
                    style={{ animation: `slideUp .45s cubic-bezier(.16,1,.3,1) ${Math.min(i, 12) * 25}ms both` }}
                  >
                    {columns.map((col) => (
                      <td key={col.accessor || col.header} className={cn("px-4 py-3 text-[13px]", col.align === "right" && "text-right", col.className)}>
                        {col.render ? (
                          col.render(row)
                        ) : (
                          <span className={cn(col.mono && "font-mono", col.bold ? "font-medium text-foreground" : "text-foreground-muted")}>
                            {row[col.accessor] ?? "—"}
                          </span>
                        )}
                      </td>
                    ))}
                    {expandable && (
                      <td className="px-4 py-3">
                        <ChevronDown size={15} className={cn("text-foreground-subtle transition-transform duration-300", isExpanded && "rotate-180 text-foreground")} />
                      </td>
                    )}
                  </tr>
                  {expandable && isExpanded && (
                    <tr className="border-b border-border bg-surface-sunken/40">
                      <td colSpan={columns.length + 1} className="px-4 py-4 animate-slide-down">
                        {renderExpanded(row)}
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
        {searchable && searchQuery && paged.length === 0 && (
          <div className="py-10 text-center text-sm text-foreground-muted">No results for “{searchQuery}”</div>
        )}
      </div>

      {paginated && totalPages > 1 && (
        <div className="flex items-center justify-between text-xs text-foreground-muted">
          <span>
            {(current - 1) * pageSize + 1}–{Math.min(current * pageSize, sorted.length)} of {sorted.length}
          </span>
          <div className="flex items-center gap-1">
            <button onClick={() => setPage(current - 1)} disabled={current === 1} className="rounded-lg p-1.5 transition-colors hover:bg-foreground/5 disabled:opacity-30" aria-label="Previous page">
              <ChevronLeft size={15} />
            </button>
            <span className="px-2 font-mono">{current} / {totalPages}</span>
            <button onClick={() => setPage(current + 1)} disabled={current === totalPages} className="rounded-lg p-1.5 transition-colors hover:bg-foreground/5 disabled:opacity-30" aria-label="Next page">
              <ChevronRight size={15} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
