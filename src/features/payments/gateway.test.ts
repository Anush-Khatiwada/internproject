// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { startGateway } from "./gateway";
afterEach(() => {
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});
describe("startGateway", () => {
  it("navigates to the local mock eSewa route instead of posting", () => {
    const assign = vi.fn();
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { assign },
    });
    startGateway({
      provider: "esewa",
      payment_id: "p",
      form_url: "/mock-gateway/p",
      fields: { amount: "1" },
    });
    expect(assign).toHaveBeenCalledWith("/mock-gateway/p");
    expect(document.querySelector("form")).toBeNull();
  });
  it("submits a hidden eSewa POST form with all fields", () => {
    const submit = vi
      .spyOn(HTMLFormElement.prototype, "submit")
      .mockImplementation(() => {});
    startGateway({
      provider: "esewa",
      payment_id: "p",
      form_url: "https://gateway.example/pay",
      fields: { amount: "1500", signature: "sig" },
    });
    const form = document.querySelector("form");
    expect(form?.method).toBe("post");
    expect(form?.action).toBe("https://gateway.example/pay");
    expect(form?.style.display).toBe("none");
    expect(
      [...form!.querySelectorAll("input")].map((i) => [i.name, i.value]),
    ).toEqual([
      ["amount", "1500"],
      ["signature", "sig"],
    ]);
    expect(submit).toHaveBeenCalledOnce();
  });
  it("redirects to Khalti URL", () => {
    const assign = vi.fn();
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { assign },
    });
    startGateway({
      provider: "khalti",
      payment_id: "p",
      payment_url: "https://khalti.example",
    });
    expect(assign).toHaveBeenCalledWith("https://khalti.example");
  });
});
