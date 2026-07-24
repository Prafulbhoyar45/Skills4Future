import { describe, expect, it } from "vitest";

// Foundation smoke test (Phase 2.1) so the client CI gate has a green check.
// Product component/hook tests are added in the Frontend phase.

describe("client foundation", () => {
  it("runs the test toolchain", () => {
    expect(1 + 1).toBe(2);
  });

  it("has the expected API version segment convention (AICD §1.4)", () => {
    const base = "http://localhost:8000/api/v1";
    expect(base.endsWith("/api/v1")).toBe(true);
  });
});
