/**
 * Vitest matcher augmentation for the `jest-axe` matcher registered in `tests/setup.ts`.
 * Must be a module (has an import) so the `declare module "vitest"` augmentation applies.
 * Test-only — no runtime impact.
 */
import "vitest";

declare module "vitest" {
  interface Assertion<T = unknown> {
    toHaveNoViolations(): T;
  }
  interface AsymmetricMatchersContaining {
    toHaveNoViolations(): void;
  }
}
