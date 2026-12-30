// Calls `callback` every `ms` while `active` is true (e.g. while agents are working on a job).
import { useEffect, useRef } from "react";

export function usePolling(callback, ms, active) {
  const saved = useRef(callback);
  saved.current = callback;

  useEffect(() => {
    if (!active) return undefined;
    const id = setInterval(() => saved.current(), ms);
    return () => clearInterval(id);
  }, [ms, active]);
}
