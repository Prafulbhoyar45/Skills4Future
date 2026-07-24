/**
 * Ambient declaration for `jest-axe` (accessibility assertions in tests).
 *
 * The package ships no types, producing TS7016 ("implicitly has an 'any' type"). This file must
 * remain a GLOBAL script (no top-level import/export) so the ambient module declaration applies.
 * Test-only — no runtime impact and no application code change.
 */
declare module "jest-axe" {
  export function axe(html: Element | string, options?: unknown): Promise<unknown>;
  // Matcher object passed to expect.extend(...) in tests/setup.ts.
  export const toHaveNoViolations: any;
}
