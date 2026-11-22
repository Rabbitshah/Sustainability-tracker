import { useEffect, useState } from "react";

// True once `loading` has lasted longer than delayMs. Fast calls never turn it on.
export function useSlowLoading(loading: boolean, delayMs = 5000) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!loading) return;
    const timer = setTimeout(() => setSlow(true), delayMs);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [loading, delayMs]);
  return loading && slow;
}
