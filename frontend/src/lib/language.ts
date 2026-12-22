import { useSyncExternalStore } from "react";
export type Language = "en" | "ne";
const listeners = new Set<() => void>();
let current: Language =
  typeof localStorage === "undefined"
    ? "en"
    : localStorage.getItem("lang") === "ne"
      ? "ne"
      : "en";
export function getLanguage(): Language {
  return current;
}
export function setLanguage(lang: Language): void {
  current = lang;
  if (typeof localStorage !== "undefined") localStorage.setItem("lang", lang);
  listeners.forEach((listener) => listener());
}
export function subscribeLanguage(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
export function useLanguage(): Language {
  return useSyncExternalStore(subscribeLanguage, getLanguage, () => "en");
}
