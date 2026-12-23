import { API_BASE_URL } from '../apiConfig';
import { isBackendWarm } from './backend';

const CACHE_MS = 20 * 1000;
let cache = { at: 0, models: null };

/**
 * The model list from the API: labels, order, and which models recently hit their free limit.
 * Returns null (and the caller keeps its bundled list) if the backend is asleep or unreachable:
 * this is a nicety, never a requirement.
 */
export async function fetchModelCatalog() {
  if (cache.models && Date.now() - cache.at < CACHE_MS) return cache.models;
  if (!isBackendWarm()) return null;
  try {
    const res = await fetch(`${API_BASE_URL}/models`, { cache: 'no-store' });
    if (!res.ok) return null;
    const models = await res.json();
    if (!Array.isArray(models) || models.length === 0) return null;
    cache = { at: Date.now(), models };
    return models;
  } catch {
    return null;
  }
}
