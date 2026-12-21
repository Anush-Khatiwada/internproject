import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { server } from "./server";
import { resetDb } from "./db";
import { login, refresh, register, getMe } from "../api/endpoints/auth";
import { getOnboarding, updateOnboarding } from "../api/endpoints/onboarding";
import { listSupportTopics } from "../api/endpoints/content";
import { getCrisisResources } from "../api/endpoints/crisis";
import { setAccessToken } from "../auth/token";
import { setLanguage } from "../lib/language";
import { meSchema, tokenPairSchema } from "../api/schemas/auth";
import { paginatedSchema } from "../api/schemas/common";
import { supportTopicSchema } from "../api/schemas/content";
import { crisisResourcesSchema } from "../api/schemas/crisis";

beforeAll(() => server.listen({ onUnhandledFrame: "bypass" }));
afterEach(() => {
  server.resetHandlers();
  resetDb();
  setAccessToken(null);
  setLanguage("en");
});
afterAll(() => server.close());
describe("MSW contract handlers", () => {
  it("logs in and returns a schema-valid token pair", async () =>
    expect(
      tokenPairSchema.parse(
        await login({ email: "demo.user@example.com", password: "Demo@12345" }),
      ),
    ).toHaveProperty("refresh"));
  it("rejects invalid login with the contract detail", async () => {
    await expect(
      login({ email: "demo.user@example.com", password: "wrong" }),
    ).rejects.toMatchObject({
      status: 401,
      message: "No active account found with the given credentials",
    });
  });
  it("rejects expired access tokens", async () => {
    setAccessToken("mock-access.c78c3f56-62a8-4a36-8f38-cf482178a501.1");
    await expect(getMe()).rejects.toMatchObject({ status: 401 });
  });
  it("rotates refresh tokens", async () => {
    const tokens = await refresh({
      refresh: `mock-refresh.c78c3f56-62a8-4a36-8f38-cf482178a501.${Date.now() + 100000}`,
    });
    expect(tokens.refresh).not.toContain("old");
  });
  it("returns DRF duplicate email validation shape", async () => {
    await expect(
      register({ email: "demo.user@example.com", password: "SafePass99" }),
    ).rejects.toMatchObject({ status: 400 });
    server.use(
      http.post("/api/auth/register/", () =>
        HttpResponse.json(
          { email: ["A user with this email already exists."] },
          { status: 400 },
        ),
      ),
    );
    await expect(
      register({ email: "demo.user@example.com", password: "SafePass99" }),
    ).rejects.toThrow();
  });
  it("localizes support topics with lang=ne and returns paginated schema", async () => {
    setLanguage("ne");
    const data = await listSupportTopics({ section: "relationship" });
    expect(
      paginatedSchema(supportTopicSchema).parse(data).results[0]?.title,
    ).toContain("नमूना");
    expect(data.count).toBe(3);
  });
  it("returns crisis resources as a plain array", async () => {
    const rows = await getCrisisResources();
    expect(crisisResourcesSchema.parse(rows)).toHaveLength(1);
    expect(Array.isArray(rows)).toBe(true);
  });
  it("onboarding update sets onboarded on me", async () => {
    const token = await login({
      email: "demo.user@example.com",
      password: "Demo@12345",
    });
    setAccessToken(token.access);
    const updated = await updateOnboarding({ primary_need: "stress" });
    expect(updated.primary_need).toBe("stress");
    expect(meSchema.parse(await getMe()).is_onboarded).toBe(true);
  });
  it("returns onboarding defaults on first get", async () => {
    const token = await login({
      email: "demo.user@example.com",
      password: "Demo@12345",
    });
    setAccessToken(token.access);
    expect((await getOnboarding()).primary_need).toBe("");
  });
});
