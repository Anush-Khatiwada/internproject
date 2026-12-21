import { http } from "msw/http";
export const handlers = [
  http.get("/api/health", () => Response.json({ status: "ok" })),
];
