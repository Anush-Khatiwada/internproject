import { z } from "zod";
export const roles = ["user", "professional", "admin"] as const;
export const languages = ["en", "ne"] as const;
export const uuidSchema = z.string().uuid();
export const registerRequestSchema = z.object({
  email: z.string().email(),
  phone: z.string().max(16).optional(),
  preferred_language: z.enum(languages).default("en"),
  password: z.string().min(1),
});
export const registerResponseSchema = z.object({
  id: uuidSchema,
  email: z.string().email(),
  phone: z.string(),
  preferred_language: z.enum(languages),
});
export const tokenRequestSchema = z.object({
  email: z.string().email(),
  password: z.string(),
});
export const tokenPairSchema = z.object({
  access: z.string(),
  refresh: z.string(),
});
export const refreshRequestSchema = z.object({ refresh: z.string() });
export const meSchema = z.object({
  id: uuidSchema,
  email: z.string().email(),
  phone: z.string(),
  role: z.enum(roles),
  preferred_language: z.enum(languages),
  is_onboarded: z.boolean(),
  date_joined: z.string(),
});
export const meUpdateRequestSchema = z.object({
  email: z.string().email().optional(),
  phone: z.string().max(16).optional(),
  preferred_language: z.enum(languages).optional(),
});
export type RegisterRequest = z.infer<typeof registerRequestSchema>;
export type RegisterResponse = z.infer<typeof registerResponseSchema>;
export type TokenRequest = z.infer<typeof tokenRequestSchema>;
export type TokenPair = z.infer<typeof tokenPairSchema>;
export type RefreshRequest = z.infer<typeof refreshRequestSchema>;
export type Me = z.infer<typeof meSchema>;
export type MeUpdateRequest = z.infer<typeof meUpdateRequestSchema>;
