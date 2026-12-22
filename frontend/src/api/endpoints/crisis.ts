import { apiFetch } from "../client";
import { parse } from "../parse";
import { crisisResourcesSchema } from "../schemas/crisis";
export async function getCrisisResources() {
  return parse(
    crisisResourcesSchema,
    await apiFetch("/crisis/resources/"),
    "crisis resources",
  );
}
