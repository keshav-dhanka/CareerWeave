// Offline copy of the models offered in the picker, shown instantly (even while the free-tier API is
// asleep). The API's `GET /models` is the source of truth: when it answers, the picker uses its list and
// marks models that just hit their free limit. A backend test checks these ids match models_config.py.
//
// `group: 'main'` models show in the first menu; `group: 'more'` ones sit under "More models".
export const AI_MODELS = [
  { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite', hint: 'Fastest, light on quota', group: 'main', isDefault: true },
  { id: 'gemini-3.1-flash-lite', label: 'Gemini 3.1 Flash Lite', hint: 'Fast and efficient', group: 'main' },
  { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash', hint: 'Newest, most capable', group: 'main' },
  { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash', hint: 'Balanced quality and speed', group: 'main' },
  { id: 'gemini-3-flash-preview', label: 'Gemini 3 Flash', hint: 'Previous generation', group: 'more' },
  { id: 'gemini-2.5-flash-lite', label: 'Gemini 2.5 Flash Lite', hint: 'Oldest, most available', group: 'more' },
  { id: 'gemini-helium', label: 'Gemini Helium', hint: 'Experimental', group: 'more' },
  { id: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen', hint: 'Experimental', group: 'more' },
];

export const DEFAULT_MODEL_ID = AI_MODELS.find((m) => m.isDefault).id;

const STORAGE_KEY = 'cw_model';

export const getModelById = (id) => AI_MODELS.find((m) => m.id === id) || null;

export const loadSavedModelId = () => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return getModelById(saved) ? saved : DEFAULT_MODEL_ID;
  } catch {
    return DEFAULT_MODEL_ID;
  }
};

export const saveModelId = (id) => {
  try {
    localStorage.setItem(STORAGE_KEY, id);
  } catch {
    /* storage unavailable: the choice just won't persist */
  }
};
