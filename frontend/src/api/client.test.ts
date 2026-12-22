import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch } from "./client";
afterEach(() => vi.restoreAllMocks());
describe("apiFetch errors and request headers", () => {
  it("normalizes DRF field and form errors", () => {
    const error = new ApiError(400, "Invalid", {
      email: ["Bad email"],
      non_field_errors: ["Try again"],
      detail: "Invalid input",
    });
    expect(error.fieldErrors()).toEqual({
      email: ["Bad email"],
      _form: ["Try again", "Invalid input"],
    });
  });
  it("uses detail as the HTTP error message", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Not allowed" }), { status: 403 }),
    );
    await expect(apiFetch("/x")).rejects.toMatchObject({
      message: "Not allowed",
      status: 403,
    });
  });
  it("sets JSON content type for a string body", async () => {
    const f = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(Response.json({ ok: true }));
    await apiFetch("/x", { method: "POST", body: '{"x":1}' });
    expect(new Headers(f.mock.calls[0]?.[1]?.headers).get("Content-Type")).toBe(
      "application/json",
    );
  });
  it("adds lang only for GET requests", async () => {
    const f = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(async () => Response.json({ ok: true }));
    await apiFetch("/support-topics/");
    await apiFetch("/support-topics/", { method: "POST", body: { x: 1 } });
    expect(String(f.mock.calls[0]?.[0])).toContain("lang=en");
    expect(String(f.mock.calls[1]?.[0])).not.toContain("lang=");
  });
  it("converts network failures to status zero ApiError", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("offline"));
    await expect(apiFetch("/x")).rejects.toMatchObject({
      status: 0,
      message: "Network error",
    });
  });
  it("returns undefined for 204 and empty response; rejects invalid successful JSON", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(new Response(""))
      .mockResolvedValueOnce(new Response("not json"));
    await expect(apiFetch("/x")).resolves.toBeUndefined();
    await expect(apiFetch("/x")).resolves.toBeUndefined();
    await expect(apiFetch("/x")).rejects.toBeInstanceOf(ApiError);
  });
});
