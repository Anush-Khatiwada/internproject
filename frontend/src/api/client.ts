import { getAccessToken } from "../auth/token";
import { getLanguage } from "../lib/language";

export class ApiError extends Error {
  public readonly status: number;
  public readonly body: unknown;
  constructor(status: number, message: string, body?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
  fieldErrors(): Record<string, string[]> {
    if (!this.body || typeof this.body !== "object" || Array.isArray(this.body))
      return {};
    const errors: Record<string, string[]> = {};
    for (const [key, value] of Object.entries(this.body)) {
      if (key === "detail" || key === "non_field_errors") {
        errors._form = [
          ...(errors._form ?? []),
          ...(Array.isArray(value) ? value.map(String) : [String(value)]),
        ];
      } else if (Array.isArray(value)) errors[key] = value.map(String);
      else if (typeof value === "string") errors[key] = [value];
    }
    return errors;
  }
}

export async function apiFetch<T>(
  path: string,
  init: Omit<RequestInit, "body"> & {
    body?: BodyInit | Record<string, unknown>;
  } = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  let body = init.body;
  if (typeof body === "string" && !headers.has("Content-Type"))
    headers.set("Content-Type", "application/json");
  else if (
    body &&
    typeof body === "object" &&
    (Object.getPrototypeOf(body) === Object.prototype ||
      Object.getPrototypeOf(body) === null)
  ) {
    body = JSON.stringify(body);
    if (!headers.has("Content-Type"))
      headers.set("Content-Type", "application/json");
  }
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";
  const url = new URL(
    `${baseUrl.replace(/\/$/, "")}/${path.replace(/^\//, "")}`,
    "http://localhost",
  );
  const localized = [
    "support-topics/",
    "exercises/",
    "professionals/",
    "crisis/resources/",
  ].some((prefix) => path.replace(/^\//, "").startsWith(prefix));
  if (
    (init.method ?? "GET").toUpperCase() === "GET" &&
    localized &&
    !url.searchParams.has("lang")
  )
    url.searchParams.set("lang", getLanguage());
  const target = baseUrl.startsWith("http")
    ? url.toString()
    : typeof window === "undefined"
      ? url.toString()
      : `${url.pathname}${url.search}`;
  let response: Response;
  try {
    response = await fetch(target, {
      ...init,
      body: body as BodyInit | null | undefined,
      headers,
    });
  } catch {
    throw new ApiError(0, "Network error");
  }
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  if (!text) return undefined as T;
  let data: unknown;
  let validJson = true;
  try {
    data = JSON.parse(text);
  } catch {
    data = text;
    validJson = false;
  }
  if (!response.ok) {
    const detail =
      data &&
      typeof data === "object" &&
      "detail" in data &&
      typeof data.detail === "string"
        ? data.detail
        : `Request failed (${response.status})`;
    throw new ApiError(response.status, detail, data);
  }
  if (!validJson)
    throw new ApiError(
      response.status,
      `Invalid JSON response (${response.status})`,
      data,
    );
  return data as T;
}
