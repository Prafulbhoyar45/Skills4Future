import { beforeEach, describe, expect, it } from "vitest";
import { useAuthStore, hasRole } from "@/store";

// A minimal HS256-shaped JWT with roles claim (payload only matters for decode).
function fakeJwt(sub: string, roles: string[]): string {
  const payload = btoa(JSON.stringify({ sub, roles }));
  return `h.${payload}.s`;
}

describe("authStore", () => {
  beforeEach(() => useAuthStore.getState().clear());

  it("sets and clears a session", () => {
    useAuthStore.getState().setSession(fakeJwt("u1", ["administrator"]), { subject: "u1", roles: ["administrator"] });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect(hasRole(useAuthStore.getState().user, "administrator")).toBe(true);
    useAuthStore.getState().clear();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
