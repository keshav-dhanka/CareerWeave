import { describe, expect, it } from 'vitest';
import { getModelLimitMessage, getModelSwitchNotice } from './modelNotice';

const response = (headers) => ({ headers: new Headers(headers) });

describe('getModelSwitchNotice', () => {
  it('says nothing when the requested model served the request', () => {
    expect(getModelSwitchNotice(response({ 'X-Model-Used': 'gemini-3.5-flash-lite' }), 'gemini-3.5-flash-lite')).toBeNull();
  });

  it('says nothing when the header is missing', () => {
    expect(getModelSwitchNotice(response({}), 'gemini-3.5-flash-lite')).toBeNull();
  });

  it('names both models when the backend had to switch', () => {
    const notice = getModelSwitchNotice(response({ 'X-Model-Used': 'gemini-3.8-flash' }), 'gemini-3.5-flash-lite');
    expect(notice).toContain('Gemini 3.5 Flash Lite');
    expect(notice).toContain('Gemini 3.8 Flash');
  });
});

describe('getModelLimitMessage', () => {
  it('returns a short message for the model_limit_reached error code', () => {
    const message = getModelLimitMessage(response({ 'X-Error-Code': 'model_limit_reached' }), 'gemini-3-flash-preview');
    expect(message).toBe('Gemini 3 Flash is at its limit. Try another model.');
  });

  it('ignores other errors', () => {
    expect(getModelLimitMessage(response({}), 'gemini-3-flash-preview')).toBeNull();
  });
});
