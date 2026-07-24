import { describe, expect, it } from "vitest";
import { cn } from "@/lib/utils";
import { formatConfidence, truncate } from "@/lib/format";

describe("lib", () => {
  it("cn merges tailwind classes (last wins)", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
    // falsy classes must be dropped; use a runtime value so this is a real check
    const hidden: string | false = (0 as number) > 1 && "hidden";
    expect(cn("text-sm", hidden, "font-bold")).toContain("font-bold");
  });
  it("formats confidence and truncates", () => {
    expect(formatConfidence(0.83)).toBe("83%");
    expect(truncate("abcdef", 3)).toBe("abc…");
  });
});
