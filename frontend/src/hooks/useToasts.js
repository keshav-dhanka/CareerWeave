import { useCallback, useEffect, useRef, useState } from 'react';

export const MAX_TOASTS = 3;
export const TOAST_MS = 4000;

/**
 * Toast queue with sane limits:
 *  - at most MAX_TOASTS at once (the oldest is dropped), so a burst of errors cannot cover the page;
 *  - an identical message that is already visible is refreshed instead of stacked.
 */
export function useToasts() {
  const [toasts, setToasts] = useState([]);
  const timers = useRef(new Map());
  const nextId = useRef(0);

  const remove = useCallback((id) => {
    clearTimeout(timers.current.get(id));
    timers.current.delete(id);
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const schedule = useCallback((id) => {
    clearTimeout(timers.current.get(id));
    timers.current.set(id, setTimeout(() => remove(id), TOAST_MS));
  }, [remove]);

  const showToast = useCallback((message, type = 'info') => {
    setToasts((prev) => {
      const same = prev.find((t) => t.message === message && t.type === type);
      if (same) {
        schedule(same.id);
        return prev;
      }
      nextId.current += 1;
      const id = nextId.current;
      const next = [...prev, { id, message, type }];
      const dropped = next.slice(0, Math.max(0, next.length - MAX_TOASTS));
      dropped.forEach((t) => {
        clearTimeout(timers.current.get(t.id));
        timers.current.delete(t.id);
      });
      schedule(id);
      return next.slice(-MAX_TOASTS);
    });
  }, [schedule]);

  useEffect(() => {
    const active = timers.current;
    return () => active.forEach((timer) => clearTimeout(timer));
  }, []);

  return { toasts, showToast };
}
