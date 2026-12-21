import type { ZodType } from "zod";
import { ApiError } from "./client";
export function parse<T>(schema: ZodType<T>, data: unknown, label: string): T {
  const result = schema.safeParse(data);
  if (result.success) return result.data;
  if (import.meta.env.DEV)
    console.error(`[API schema mismatch] ${label}`, result.error.issues);
  throw new ApiError(
    0,
    `Invalid API response for ${label}: ${result.error.issues.map((issue) => `${issue.path.join(".") || "(root)"} ${issue.message}`).join("; ")}`,
  );
}
