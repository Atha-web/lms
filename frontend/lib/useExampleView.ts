import { useSyncExternalStore } from "react";

/** How worked examples are shown in lessons: as plain text or as a visual step-by-step flow. Remembered per browser. */
export type ExampleView = "text" | "visual";
const KEY = "lms_example_view";
const listeners = new Set<() => void>();

export function setExampleView(v: ExampleView) {
  try { localStorage.setItem(KEY, v); } catch { /* storage may be blocked; the choice then lasts for this page only */ }
  memory = v;
  listeners.forEach((f) => f());
}
let memory: ExampleView | null = null;
const read = (): ExampleView => {
  if (memory) return memory;
  try { return localStorage.getItem(KEY) === "text" ? "text" : "visual"; } catch { return "visual"; }
};

export function useExampleView(): ExampleView {
  return useSyncExternalStore((cb) => { listeners.add(cb); return () => { listeners.delete(cb); }; }, read, () => "visual");
}
