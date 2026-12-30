// Loads data once (and again when `deps` change). Returns { data, error, loading, reload, setData }.
import { useCallback, useEffect, useRef, useState } from "react";

export function useAsync(load, deps = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const latest = useRef(0);

  const reload = useCallback(async ({ quiet = false } = {}) => {
    const call = ++latest.current;
    if (!quiet) setLoading(true);
    try {
      const result = await load();
      if (call === latest.current) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (call === latest.current) setError(err);
    } finally {
      if (call === latest.current) setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    reload();
  }, [reload]);

  return { data, error, loading, reload, setData };
}
