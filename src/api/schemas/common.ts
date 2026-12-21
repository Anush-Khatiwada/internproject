import { z } from "zod";
export const decimalStringSchema = z.string().regex(/^\d+(\.\d+)?$/);
export const localizedTextSchema = z.object({ en: z.string(), ne: z.string() });
export const paginatedSchema = <T extends z.ZodType>(item: T) =>
  z.object({
    count: z.number(),
    next: z.string().nullable(),
    previous: z.string().nullable(),
    results: z.array(item),
  });
export const drfErrorSchema = z
  .object({ detail: z.string().optional(), code: z.string().optional() })
  .catchall(z.union([z.string(), z.array(z.string())]));
export type DecimalString = z.infer<typeof decimalStringSchema>;
export type LocalizedText = z.infer<typeof localizedTextSchema>;
export type DrfError = z.infer<typeof drfErrorSchema>;
export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};
