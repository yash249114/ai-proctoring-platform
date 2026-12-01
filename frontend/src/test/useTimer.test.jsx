import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import useTimer from '../hooks/useTimer';

describe('useTimer', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('initializes with correct time', () => {
    const { result } = renderHook(() => useTimer(60));
    expect(result.current.timeLeft).toBe(3600);
    expect(result.current.isExpired).toBe(false);
    expect(result.current.isWarning).toBe(false);
  });

  it('counts down every second', () => {
    const { result } = renderHook(() => useTimer(1));
    expect(result.current.timeLeft).toBe(60);

    act(() => { vi.advanceTimersByTime(1000); });
    expect(result.current.timeLeft).toBe(59);

    act(() => { vi.advanceTimersByTime(1000); });
    expect(result.current.timeLeft).toBe(58);
  });

  it('calls onExpire when time runs out', () => {
    let expired = false;
    const { result } = renderHook(() => useTimer(0.05, () => { expired = true; }));

    act(() => { vi.advanceTimersByTime(3000); });
    expect(result.current.isExpired).toBe(true);
    expect(expired).toBe(true);
  });

  it('sets isWarning when under 5 minutes', () => {
    const { result } = renderHook(() => useTimer(10));

    act(() => { vi.advanceTimersByTime(5 * 60 * 1000 + 1000); });
    expect(result.current.isWarning).toBe(true);
  });

  it('formats time correctly', () => {
    const { result } = renderHook(() => useTimer(1));
    expect(result.current.formatTime()).toBe('01:00');

    act(() => { vi.advanceTimersByTime(1000); });
    expect(result.current.formatTime()).toBe('00:59');
  });

  it('handles zero duration', () => {
    const { result } = renderHook(() => useTimer(0));
    expect(result.current.timeLeft).toBe(0);
  });
});