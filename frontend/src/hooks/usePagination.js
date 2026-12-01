import { useMemo } from "react";

export default function usePagination(items, pageSize = 10) {
  const totalPages = Math.ceil(items.length / pageSize);

  const paginate = (page) => {
    const start = (page - 1) * pageSize;
    return items.slice(start, start + pageSize);
  };

  return { totalPages, paginate, pageSize };
}