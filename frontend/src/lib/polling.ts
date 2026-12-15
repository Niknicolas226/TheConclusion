import { useEffect, useRef, useState } from "react";

// Polls fn until isDone(value). `trigger` is bumped by the server-sent-events listener to refresh
// immediately; polling stays on as the fallback when events are blocked or dropped.
export function usePolling<T>(fn: () => Promise<T>, isDone: (value: T) => boolean, intervalMs = 4000, trigger = 0) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fnRef = useRef(fn);
  const doneRef = useRef(isDone);
  fnRef.current = fn;
  doneRef.current = isDone;

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;
    const tick = async () => {
      try {
        const value = await fnRef.current();
        if (stopped) return;
        setData(value);
        setError(null);
        if (doneRef.current(value)) return;
      } catch (e) {
        if (!stopped) setError(String(e));
      }
      if (!stopped) timer = window.setTimeout(tick, intervalMs);
    };
    tick();
    return () => {
      stopped = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [intervalMs, trigger]);

  return { data, error };
}
