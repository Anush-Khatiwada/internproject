import { getAccessToken } from "../auth/token";
import { getLanguage } from "../lib/language";

export class ApiError extends Error {
  public readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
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
  if (localized && !url.searchParams.has("lang"))
    url.searchParams.set("lang", getLanguage());
  const target = baseUrl.startsWith("http")
    ? url.toString()
    : `${url.pathname}${url.search}`;
  const response = await fetch(target, { ...init, headers });
  if (!response.ok)
    throw new ApiError(
      response.status,
      `API request failed with status ${response.status}`,
    );
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
