// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, act, waitFor } from "@testing-library/react";
import { filterProfessionals } from "./endpoints/professionals";
import { useSlots } from "./hooks/professionals";
import { createBooking } from "./endpoints/booking";
import { useCreateJournalEntry } from "./hooks/journal";

afterEach(() => vi.restoreAllMocks());
describe("endpoint and hook behaviors", () => {
  it("filters professional names client-side without requiring server search", () => {
    const people = [
      { id: "1", display_name: "Asha Rai" },
      { id: "2", display_name: "Bikash" },
    ] as Parameters<typeof filterProfessionals>[0];
    expect(filterProfessionals(people, "ASHA")).toHaveLength(1);
    expect(filterProfessionals(people, "ASHA")[0]?.display_name).toBe(
      "Asha Rai",
    );
  });
  it("keeps slots query disabled until id and date are set", () => {
    const { result } = renderHook(() => useSlots("", ""), {
      wrapper: ({ children }) => (
        <QueryClientProvider client={new QueryClient()}>
          {children}
        </QueryClientProvider>
      ),
    });
    expect(result.current.fetchStatus).toBe("idle");
    expect(result.current.isPending).toBe(true);
  });
  it("sends booking start unchanged", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(
          JSON.stringify({
            id: "123e4567-e89b-12d3-a456-426614174000",
            start: "2026-12-22T10:00:00+05:45",
            session_type: "video",
            notes: "",
            status: "pending_payment",
            amount: "1500.00",
            next_step: { action: "payment", body: {} },
          }),
        ),
      );
    const start = "2026-12-22T10:00:00+05:45";
    await createBooking({ professional_id: "p", start });
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body)).start).toBe(
      start,
    );
  });
  it("journal create invalidates the journal list", async () => {
    const client = new QueryClient();
    const invalidate = vi.spyOn(client, "invalidateQueries");
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 1,
          content: "Entry",
          created_at: "2026-12-22T00:00:00Z",
          updated_at: "2026-12-22T00:00:00Z",
        }),
        { status: 201 },
      ),
    );
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
    const { result } = renderHook(() => useCreateJournalEntry(), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ content: "Entry" });
    });
    await waitFor(() =>
      expect(invalidate).toHaveBeenCalledWith({ queryKey: ["journal"] }),
    );
  });
});
