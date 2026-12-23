import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { MAX_TOASTS, TOAST_MS, useToasts } from './useToasts';

describe('useToasts', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('shows a toast and removes it after a few seconds', () => {
    const { result } = renderHook(() => useToasts());
    act(() => result.current.showToast('Hello', 'info'));
    expect(result.current.toasts.map((t) => t.message)).toEqual(['Hello']);
    act(() => vi.advanceTimersByTime(TOAST_MS + 10));
    expect(result.current.toasts).toEqual([]);
  });

  it('never shows more than the maximum, dropping the oldest', () => {
    const { result } = renderHook(() => useToasts());
    act(() => {
      ['a', 'b', 'c', 'd', 'e'].forEach((m) => result.current.showToast(m, 'error'));
    });
    expect(result.current.toasts.map((t) => t.message)).toEqual(['c', 'd', 'e']);
    expect(result.current.toasts).toHaveLength(MAX_TOASTS);
  });

  it('refreshes an identical visible toast instead of stacking it', () => {
    const { result } = renderHook(() => useToasts());
    act(() => result.current.showToast('Same', 'error'));
    act(() => vi.advanceTimersByTime(3000));
    act(() => result.current.showToast('Same', 'error'));
    expect(result.current.toasts).toHaveLength(1);
    act(() => vi.advanceTimersByTime(3000)); // would have expired without the refresh
    expect(result.current.toasts).toHaveLength(1);
    act(() => vi.advanceTimersByTime(1500));
    expect(result.current.toasts).toHaveLength(0);
  });
});
