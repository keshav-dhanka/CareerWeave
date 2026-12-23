import { getModelById } from '../data/models';

/**
 * If the server had to switch AI models mid-request (the picked one ran out of free quota), it says so
 * in the X-Model-Used header. Returns a short message for the user, or null when nothing changed.
 */
export function getModelSwitchNotice(response, requestedId) {
  const used = response.headers.get('X-Model-Used');
  if (!used || used === requestedId) return null;
  const requestedLabel = getModelById(requestedId)?.label || requestedId;
  const usedLabel = getModelById(used)?.label || used;
  return `${requestedLabel} reached its free limit, so your roadmap was generated with ${usedLabel}.`;
}

/**
 * When the model the user picked is already out of free quota, the server refuses (instead of silently
 * using another model) and sets X-Error-Code. Returns the toast message, or null for other errors.
 */
export function getModelLimitMessage(response, requestedId) {
  if (response.headers.get('X-Error-Code') !== 'model_limit_reached') return null;
  const label = getModelById(requestedId)?.label || 'The selected model';
  return `${label} is at its limit. Try another model.`;
}
