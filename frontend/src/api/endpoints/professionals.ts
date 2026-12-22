import { apiFetch } from "../client";
import { parse } from "../parse";
import { paginatedSchema } from "../schemas/common";
import {
  professionalListSchema,
  professionalDetailSchema,
  slotsResponseSchema,
  professionalApplyRequestSchema,
  professionalApplyResponseSchema,
  type ProfessionalList,
} from "../schemas/professionals";
function query(values: Record<string, string | number | undefined>) {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(values))
    if (v !== undefined) p.set(k, String(v));
  return p.toString();
}
export function filterProfessionals(items: ProfessionalList[], search = "") {
  const term = search.trim().toLocaleLowerCase();
  return term
    ? items.filter((p) => p.display_name.toLocaleLowerCase().includes(term))
    : items;
}
export async function listProfessionals(params: {
  page: number;
  speciality?: string;
  language?: string;
}) {
  return parse(
    paginatedSchema(professionalListSchema),
    await apiFetch(`/professionals/?${query(params)}`),
    "professionals",
  );
}
export async function getProfessional(id: string) {
  return parse(
    professionalDetailSchema,
    await apiFetch(`/professionals/${id}/`),
    "professional",
  );
}
export async function getSlots(id: string, date: string) {
  return parse(
    slotsResponseSchema,
    await apiFetch(
      `/professionals/${id}/slots/?date=${encodeURIComponent(date)}`,
    ),
    "professional slots",
  );
}
export async function applyAsProfessional(input: unknown) {
  return parse(
    professionalApplyResponseSchema,
    await apiFetch("/professionals/apply/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(professionalApplyRequestSchema.parse(input)),
    }),
    "professional application",
  );
}
