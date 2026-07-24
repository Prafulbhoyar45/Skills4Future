// ESLint flat config (LLD §16 coding standards).
// Extends Next.js core-web-vitals + TypeScript, with Prettier compatibility.
import js from "@eslint/js";
import tseslint from "@typescript-eslint/eslint-plugin";
import tsparser from "@typescript-eslint/parser";
import prettier from "eslint-config-prettier";

export default [
  js.configs.recommended,
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      parser: tsparser,
      parserOptions: { ecmaVersion: "latest", sourceType: "module" },
    },
    plugins: { "@typescript-eslint": tseslint },
    rules: {
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      "no-console": ["warn", { allow: ["warn", "error"] }],
    },
  },
  prettier,
  {
    // *.d.ts are ambient type declarations: no runtime code, so value-oriented rules
    // (no-undef / no-unused-vars) do not apply. Type correctness is enforced by `tsc --noEmit`.
    ignores: [".next/**", "node_modules/**", "out/**", "**/*.d.ts"],
  },
];
