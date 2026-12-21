import { afterEach, describe, expect, it, vi } from "vitest";
import { z } from "zod";
import { parse } from "./parse";
import { ApiError, apiFetch } from "./client";
import { setLanguage } from "../lib/language";
import { login } from "./endpoints/auth";
import { listSupportTopics } from "./endpoints/content";
import { formatSlotKathmandu } from "../lib/datetime";

afterEach(() => {
  vi.restoreAllMocks();
  setLanguage("en");
});
describe("API helpers", () => {
  it("throws ApiError with details for invalid response", () => {
    expect(() =>
      parse(z.object({ id: z.number() }), { id: "wrong" }, "sample"),
    ).toThrowError(ApiError);
  });
  it("adds current language to localized GET requests", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(
          JSON.stringify({ count: 0, next: null, previous: null, results: [] }),
        ),
      );
    setLanguage("ne");
    await listSupportTopics();
    expect(String(fetchMock.mock.calls[0]?.[0])).toContain("lang=ne");
  });
  it("returns token pair from login", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ access: "a", refresh: "r" })),
    );
    await expect(
      login({ email: "a@example.com", password: "p" }),
    ).resolves.toEqual({ access: "a", refresh: "r" });
  });
  it("parses paginated list response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          count: 1,
          next: null,
          previous: null,
          results: [
            { id: 1, section: "relationship", title: "Title", body: "Body" },
          ],
        }),
      ),
    );
    await expect(listSupportTopics()).resolves.toMatchObject({
      count: 1,
      results: [{ id: 1 }],
    });
  });
  it("formats Kathmandu time from UTC and offset inputs", () => {
    expect(formatSlotKathmandu("2026-12-22T04:15:00Z")).toBe(
      "Tue 22 Dec, 10:00",
    );
    expect(formatSlotKathmandu("2026-12-22T10:00:00+05:45")).toBe(
      "Tue 22 Dec, 10:00",
    );
  });
  it("does not replace explicit language query parameter", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(
          JSON.stringify({ count: 0, next: null, previous: null, results: [] }),
        ),
      );
    setLanguage("ne");
    await apiFetch("/support-topics/?lang=en");
    expect(String(fetchMock.mock.calls[0]?.[0])).toContain("lang=en");
  });
});
