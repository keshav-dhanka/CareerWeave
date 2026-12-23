import { useEffect } from 'react';

const BASE = 'CareerWeave';

/** Sets the browser tab title for the current page ("Page | CareerWeave"); restores the base title on exit. */
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | ${BASE}` : `${BASE}: AI career roadmaps`;
    return () => {
      document.title = `${BASE}: AI career roadmaps`;
    };
  }, [title]);
}
