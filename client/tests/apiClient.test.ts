import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiClient, configureAuth } from "@/services";

afterEach(() => vi.restoreAllMocks());

describe("apiClient", () => {
  it("returns JSON on success and sends correlation id", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const res = await apiClient.get<{ ok: boolean }>("/x");
    expect(res.ok).toBe(true);
    // noUncheckedIndexedAccess: assert the call exists before indexing into it.
    const firstCall = fetchMock.mock.calls[0];
    expect(firstCall).toBeDefined();
    const headers = (firstCall![1] as RequestInit).headers as Record<string, string>;
    expect(headers["X-Correlation-Id"]).toBeTruthy();
  });

  it("maps errors to ApiError and triggers onUnauthorized on 401", async () => {
    const onUnauth = vi.fn();
    configureAuth(() => null, onUnauth);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ code: "auth.unauthenticated", message: "no", category: "authentication", correlation_id: "-", retryable: false }), { status: 401 }),
    ));
    await expect(apiClient.post("/y", {})).rejects.toBeInstanceOf(ApiError);
    expect(onUnauth).toHaveBeenCalled();
  });
});
