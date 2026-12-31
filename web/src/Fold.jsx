import { useSyncExternalStore } from 'react';

const PHONE = '(max-width: 760px)';
const watch = (changed) => {
  const query = window.matchMedia?.(PHONE);
  query?.addEventListener?.('change', changed);
  return () => query?.removeEventListener?.('change', changed);
};

/** Follows the same width as the phone rules in story.css and proof.css. */
export const usePhone = () => useSyncExternalStore(watch, () => window.matchMedia?.(PHONE).matches ?? false);

/** On a phone the small print opens with a tap, so that a section fits one screen. Anywhere wider it is simply there. */
export default function Fold({ label, children }) {
  return usePhone() ? <details className="fold"><summary>{label}</summary>{children}</details> : children;
}
