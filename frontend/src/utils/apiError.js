const FIELD_LABELS = {
  email: 'Email',
  password: 'Password',
  new_password: 'New password',
  full_name: 'Name',
  user_prompt: 'Prompt',
};

/**
 * Turns a FastAPI `detail` (a string, or a list of validation errors) into a readable message.
 */
export function formatApiError(detail, fallback = 'Something went wrong. Please try again.') {
  if (!detail) return fallback;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map((item) => {
      const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : '';
      const label = FIELD_LABELS[field] || (typeof field === 'string' ? field : '');
      if (field === 'email') return 'Please enter a valid email address (for example name@example.com).';
      const msg = (item.msg || 'is invalid').replace(/^Value error, /, '');
      return label ? `${label}: ${msg}` : msg;
    });
    return messages.join(' ');
  }
  return fallback;
}

/** Same rule of thumb as the server: something@domain.tld (the server stays the final judge). */
export const isValidEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test((value || '').trim());

/** True when the server answered 422 {code: 'needs_more_info'}: the prompt lacked details we should ask for. */
export const isNeedsMoreInfo = (response, data) =>
  response.status === 422 && data?.detail?.code === 'needs_more_info';
