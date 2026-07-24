import { describe, expect, it } from "vitest";
import { cn } from "@/lib/utils";
import { formatConfidence, truncate } from "@/lib/format";

describe("lib", () => {
  it("cn merges tailwind classes (last wins)", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
    expect(cn("text-sm", false && "hidden", "font-bold")).toContain("font-bold");
  });
  it("formats confidence and truncates", () => {
    expect(formatConfidence(0.83)).toBe("83%");
    expect(truncate("abcdef", 3)).toBe("abc…");
  });
});
