import { describe, expect, it } from "vitest";
import { VOICE_BCP47 } from "@/hooks/useVoice";

describe("voice language mapping", () => {
  it("maps app languages to BCP-47 speech locales", () => {
    expect(VOICE_BCP47.en).toBe("en-US");
    expect(VOICE_BCP47.hi).toBe("hi-IN");
    expect(VOICE_BCP47.gu).toBe("gu-IN");
  });

  it("covers exactly the three supported languages", () => {
    expect(Object.keys(VOICE_BCP47).sort()).toEqual(["en", "gu", "hi"]);
  });
});
