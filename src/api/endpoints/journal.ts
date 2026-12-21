import { apiFetch } from "../client";
import { parse } from "../parse";
import { paginatedSchema } from "../schemas/common";
import {
  journalEntrySchema,
  journalCreateRequestSchema,
  journalUpdateRequestSchema,
} from "../schemas/journal";
export async function listJournal() {
  return parse(
    paginatedSchema(journalEntrySchema),
    await apiFetch("/journal/"),
    "journal list",
  );
}
export async function getJournalEntry(id: number) {
  return parse(
    journalEntrySchema,
    await apiFetch(`/journal/${id}/`),
    "journal entry",
  );
}
export async function createJournalEntry(input: unknown) {
  return parse(
    journalEntrySchema,
    await apiFetch("/journal/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(journalCreateRequestSchema.parse(input)),
    }),
    "journal create",
  );
}
export async function updateJournalEntry(id: number, input: unknown) {
  return parse(
    journalEntrySchema,
    await apiFetch(`/journal/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(journalUpdateRequestSchema.parse(input)),
    }),
    "journal update",
  );
}
export async function deleteJournalEntry(id: number) {
  await apiFetch(`/journal/${id}/`, { method: "DELETE" });
}
