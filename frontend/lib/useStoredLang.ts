import { useSyncExternalStore } from "react";
import { asLang, Lang } from "@/lib/i18n";

/** The language chosen before signing in (login page). After sign-in the account's own language takes over. */
export const LANG_KEY = "lms_lang";
const listeners = new Set<() => void>();

export function setStoredLang(l: Lang) {
  try { localStorage.setItem(LANG_KEY, l); } catch { /* storage may be blocked; the choice then lasts for this page only */ }
  listeners.forEach((f) => f());
}
export function hasStoredLang(): boolean {
  try { return localStorage.getItem(LANG_KEY) !== null; } catch { return false; }
}
const read = (): Lang => { try { return asLang(localStorage.getItem(LANG_KEY)); } catch { return "en"; } };

export function useStoredLang(): Lang {
  return useSyncExternalStore((cb) => { listeners.add(cb); return () => { listeners.delete(cb); }; }, read, () => "en");
}
