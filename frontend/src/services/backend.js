import { API_BASE_URL } from '../apiConfig';

/**
 * Backend wake-up helper.
 *
 * The API runs on a free host that goes to sleep after ~15 minutes without traffic, and the first
 * request afterwards can take up to a minute. The public pages (landing page, example roadmaps) do not
 * need the backend at all, so we only wake it:
 *   1. silently when the site opens (prewarmBackend), and
 *   2. right before a request that truly needs it (wakeBackend), so the loading screen can show a
 *      "connecting" stage instead of an error. If it is already awake, nothing extra is shown.
 */

const HEALTH_URL = `${API_BASE_URL}/api/health`;
const WARM_WINDOW_MS = 10 * 60 * 1000; // host sleeps after 15 min idle; be conservative
const ATTEMPT_TIMEOUT_MS = 25000;
const MAX_ATTEMPTS = 4;

let lastOkAt = 0;
let inflight = null;

export const markBackendAwake = () => {
  lastOkAt = Date.now();
};

export const isBackendWarm = () => Date.now() - lastOkAt < WARM_WINDOW_MS;

const pingOnce = async () => {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ATTEMPT_TIMEOUT_MS);
  try {
    const res = await fetch(HEALTH_URL, { signal: controller.signal, cache: 'no-store' });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
};

/** Resolves true once the backend answers, false if it never did. Shares one in-flight ping. */
export const wakeBackend = () => {
  if (isBackendWarm()) return Promise.resolve(true);
  if (!inflight) {
    inflight = (async () => {
      for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt += 1) {
        if (await pingOnce()) {
          markBackendAwake();
          return true;
        }
      }
      return false;
    })().finally(() => {
      inflight = null;
    });
  }
  return inflight;
};

/** Fire-and-forget warm-up used when the site first opens. */
export const prewarmBackend = () => {
  wakeBackend();
};
