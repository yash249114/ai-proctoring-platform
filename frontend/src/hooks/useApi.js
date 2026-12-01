import { useCallback, useEffect, useRef, useState } from "react";
import api from "../api/axios";
import { errMsg } from "../lib/cn";

/** GET `url` on mount (and when deps change). Returns { data, loading, error, refetch, setData }. */
export default function useApi(url, { enabled = true, initial = null } = {}) {
  const [data, setData] = useState(initial);
  const [loading, setLoading] = useState(Boolean(enabled && url));
  const [error, setError] = useState(null);
  const alive = useRef(true);

  const refetch = useCallback(
    async ({ silent = false } = {}) => {
      if (!url) return;
      if (!silent) setLoading(true);
      setError(null);
      try {
        const res = await api.get(url);
        if (alive.current) setData(res.data);
        return res.data;
      } catch (e) {
        if (alive.current) setError(errMsg(e, "Failed to load data"));
      } finally {
        if (alive.current) setLoading(false);
      }
    },
    [url]
  );

  useEffect(() => {
    alive.current = true;
    if (enabled) refetch();
    return () => {
      alive.current = false;
    };
  }, [enabled, refetch]);

  return { data, loading, error, refetch, setData };
}
