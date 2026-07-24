import { describe, expect, it } from "vitest";
import { parseBlock } from "@/services/sseClient";

describe("SSE parsing", () => {
  it("parses a token event", () => {
    const evt = parseBlock('event: token\ndata: {"delta":"Hello ","index":0}');
    expect(evt?.event).toBe("token");
    expect((evt?.data as { delta: string }).delta).toBe("Hello ");
  });
  it("ignores heartbeat comments", () => {
    expect(parseBlock(": keep-alive")).toBeNull();
  });
});
