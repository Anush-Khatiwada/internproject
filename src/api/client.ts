import { getAccessToken } from "../auth/token";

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
  const response = await fetch(
    `${baseUrl.replace(/\/$/, "")}/${path.replace(/^\//, "")}`,
    { ...init, headers },
  );
  if (!response.ok)
    throw new ApiError(
      response.status,
      `API request failed with status ${response.status}`,
    );
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
