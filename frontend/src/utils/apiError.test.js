import { describe, expect, it } from 'vitest';
import { formatApiError, isNeedsMoreInfo, isValidEmail } from './apiError';

describe('formatApiError', () => {
  it('returns string details as they are', () => {
    expect(formatApiError('Nope')).toBe('Nope');
  });

  it('falls back when there is no detail', () => {
    expect(formatApiError(undefined, 'Fallback')).toBe('Fallback');
    expect(formatApiError(null)).toMatch(/something went wrong/i);
  });

  it('turns FastAPI validation errors into readable text', () => {
    const detail = [
      { loc: ['body', 'password'], msg: 'Value error, Password must be at least 8 characters' },
      { loc: ['body', 'email'], msg: 'bad' },
    ];
    const text = formatApiError(detail);
    expect(text).toContain('Password: Password must be at least 8 characters');
    expect(text).toContain('valid email address');
  });

  it('does not render structured objects as [object Object]', () => {
    expect(formatApiError({ code: 'x' }, 'Fallback')).toBe('Fallback');
  });
});

describe('isNeedsMoreInfo', () => {
  it('is true only for a 422 with the needs_more_info code', () => {
    const data = { detail: { code: 'needs_more_info' } };
    expect(isNeedsMoreInfo({ status: 422 }, data)).toBe(true);
    expect(isNeedsMoreInfo({ status: 400 }, data)).toBe(false);
    expect(isNeedsMoreInfo({ status: 422 }, { detail: 'other' })).toBe(false);
    expect(isNeedsMoreInfo({ status: 422 }, undefined)).toBe(false);
  });
});

describe('isValidEmail', () => {
  it('accepts normal addresses and rejects obvious mistakes', () => {
    expect(isValidEmail(' name@example.com ')).toBe(true);
    expect(isValidEmail('name@example')).toBe(false);
    expect(isValidEmail('name example@x.com')).toBe(false);
    expect(isValidEmail('')).toBe(false);
  });
});
