import { useState, useEffect, useRef, useCallback } from "react";

export default function useTimer(durationMinutes, onExpire, initialSeconds) {
  const [timeLeft, setTimeLeft] = useState(() =>
    Math.max(0, Math.round(initialSeconds ?? durationMinutes * 60))
  );
  const [isExpired, setIsExpired] = useState(false);
  const expireCalled = useRef(false);
  const onExpireRef = useRef(onExpire);

  // Keep callback ref in sync without triggering effect re-runs
  useEffect(() => { onExpireRef.current = onExpire; }, [onExpire]);

  useEffect(() => {
    if (isExpired) return;

    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [isExpired]);

  // Handle expiry separately
  useEffect(() => {
    if (timeLeft <= 0 && !expireCalled.current) {
      expireCalled.current = true;
      setIsExpired(true);
      onExpireRef.current?.();
    }
  }, [timeLeft]);

  const formatTime = useCallback(() => {
    const m = Math.floor(timeLeft / 60);
    const s = timeLeft % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }, [timeLeft]);

  const isWarning = timeLeft <= 300 && timeLeft > 0;

  return { timeLeft, isExpired, formatTime, isWarning };
}
