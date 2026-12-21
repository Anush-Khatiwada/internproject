/* eslint-disable @typescript-eslint/no-explicit-any */
import { getDb } from "./db";
export function paginate<T>(items: T[], page = 1, pageSize = 20) {
  const count = items.length,
    start = (page - 1) * pageSize,
    origin = "http://localhost/api/mock-list/";
  return {
    count,
    next: start + pageSize < count ? `${origin}?page=${page + 1}` : null,
    previous: page > 1 ? `${origin}?page=${page - 1}` : null,
    results: items.slice(start, start + pageSize),
  };
}
export const drfError = (fields: Record<string, string | string[]>) =>
  Response.json(
    Object.fromEntries(
      Object.entries(fields).map(([k, v]) => [k, Array.isArray(v) ? v : [v]]),
    ),
    { status: 400 },
  );
export const detailError = (status: number, detail: string) =>
  Response.json({ detail }, { status });
export function localize(value: unknown, lang: string) {
  if (value && typeof value === "object" && "en" in value) {
    const obj = value as Record<string, string>;
    return obj[lang] ?? obj.en;
  }
  return value;
}
export function requireAuth(request: Request) {
  const token =
    request.headers.get("authorization")?.replace(/^Bearer\s+/i, "") ?? "";
  const match = /^mock-access\.([\w-]+)\.(\d+)$/.exec(token);
  if (!match || Number(match[2]) < Date.now()) return null;
  return getDb().users.find((u: any) => u.id === match[1]) ?? null;
}
export async function delay() {
  const ms = Number(import.meta.env.VITE_MOCK_DELAY_MS ?? 300);
  if (ms > 0) await new Promise((r) => setTimeout(r, ms));
}
export function unauthorized(request: Request) {
  const token = request.headers.get("authorization");
  if (!token)
    return detailError(401, "Authentication credentials were not provided.");
  return Response.json(
    {
      detail: "Given token not valid for any token type",
      code: "token_not_valid",
    },
    { status: 401 },
  );
}
export function language(
  request: Request,
  user?: { preferred_language: string },
) {
  return (
    new URL(request.url).searchParams.get("lang") ??
    user?.preferred_language ??
    "en"
  );
}
