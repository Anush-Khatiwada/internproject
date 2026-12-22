import { z } from "zod";
export const crisisResourceSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  phone: z.string(),
  alt_phone: z.string(),
  description: z.string(),
  region: z.string(),
  is_24_7: z.boolean(),
});
export const crisisResourcesSchema = z.array(crisisResourceSchema);
export type CrisisResource = z.infer<typeof crisisResourceSchema>;
export type CrisisResources = z.infer<typeof crisisResourcesSchema>;
