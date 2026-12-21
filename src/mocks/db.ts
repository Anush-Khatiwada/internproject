/* eslint-disable @typescript-eslint/no-explicit-any */
import { seed } from "./data/seed";
const key = "mock-db-v1";
type Database = any;
function load(): Database {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as Database) : structuredClone(seed);
  } catch {
    return structuredClone(seed);
  }
}
export let db: Database = load();
export function persist() {
  if (typeof localStorage !== "undefined")
    localStorage.setItem(key, JSON.stringify(db));
}
export function resetDb() {
  db = structuredClone(seed);
  persist();
}
export function getDb() {
  return db;
}
export function setDb(next: Database) {
  db = next;
  persist();
}
if (typeof localStorage !== "undefined" && !localStorage.getItem(key))
  persist();
