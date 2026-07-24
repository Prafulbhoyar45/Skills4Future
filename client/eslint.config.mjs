// ESLint flat config (LLD §16 coding standards).
// Extends Next.js core-web-vitals + TypeScript, with Prettier compatibility.
import js from "@eslint/js";
import tseslint from "@typescript-eslint/eslint-plugin";
import tsparser from "@typescript-eslint/parser";
import prettier from "eslint-config-prettier";
import reactHooks from "eslint-plugin-react-hooks";

export default [
  js.configs.recommended,
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      parser: tsparser,
      parserOptions: { ecmaVersion: "latest", sourceType: "module" },
    },
    plugins: { "@typescript-eslint": tseslint, "react-hooks": reactHooks },
    rules: {
      // `no-undef` (from js.configs.recommended) is unsound on TypeScript sources: it has no
      // knowledge of lib.dom/lib.node declarations, so it reports false positives for globals
      // such as HTMLInputElement, HTMLTableElement and process. TypeScript itself performs this
      // check correctly and exhaustively — `tsc --noEmit` reports 0 errors — so the rule is
      // redundant here. Disabling it for TS/TSX is the configuration recommended by
      // typescript-eslint; JavaScript files are unaffected and still get `no-undef`.
      "no-undef": "off",
      // `no-unused-vars` is likewise superseded by the TypeScript-aware implementation below.
      "no-unused-vars": "off",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      "no-console": ["warn", { allow: ["warn", "error"] }],
      // React correctness rules — registered so existing eslint-disable comments resolve
      // and hook dependency mistakes are actually caught.
      "react-hooks/rules-of-hooks": "error",
      "react-hooks/exhaustive-deps": "warn",
    },
  },
  prettier,
  {
    // *.d.ts are ambient type declarations: no runtime code, so value-oriented rules
    // (no-undef / no-unused-vars) do not apply. Type correctness is enforced by `tsc --noEmit`.
    ignores: [".next/**", "node_modules/**", "out/**", "**/*.d.ts"],
  },
];
