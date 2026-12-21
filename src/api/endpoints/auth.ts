import { apiFetch } from "../client";
import { parse } from "../parse";
import {
  meSchema,
  registerRequestSchema,
  registerResponseSchema,
  tokenRequestSchema,
  tokenPairSchema,
  refreshRequestSchema,
  meUpdateRequestSchema,
} from "../schemas/auth";
export async function register(input: unknown) {
  return parse(
    registerResponseSchema,
    await apiFetch("/auth/register/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(registerRequestSchema.parse(input)),
    }),
    "register response",
  );
}
export async function login(input: unknown) {
  return parse(
    tokenPairSchema,
    await apiFetch("/auth/token/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(tokenRequestSchema.parse(input)),
    }),
    "token response",
  );
}
export async function refresh(input: unknown) {
  return parse(
    tokenPairSchema,
    await apiFetch("/auth/token/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(refreshRequestSchema.parse(input)),
    }),
    "refresh response",
  );
}
export async function getMe() {
  return parse(meSchema, await apiFetch("/auth/me/"), "me response");
}
export async function updateMe(input: unknown) {
  return parse(
    meSchema,
    await apiFetch("/auth/me/", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(meUpdateRequestSchema.parse(input)),
    }),
    "me update response",
  );
}
