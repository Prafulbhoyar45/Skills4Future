"use client";
import * as React from "react";
import { useUiStore } from "@/store";

/** Applies light/dark theme to <html> (data-theme + class) — theme-aware per HLD §4. */
export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const theme = useUiStore((s) => s.theme);
  const hydrateTheme = useUiStore((s) => s.hydrateTheme);

  React.useEffect(() => { hydrateTheme(); }, [hydrateTheme]);

  React.useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const resolve = () => (theme === "system" ? (media.matches ? "dark" : "light") : theme);
    const apply = () => {
      const value = resolve();
      root.setAttribute("data-theme", value);
      root.classList.toggle("dark", value === "dark");
    };
    apply();
    if (theme === "system") {
      media.addEventListener("change", apply);
      return () => media.removeEventListener("change", apply);
    }
  }, [theme]);

  return <>{children}</>;
}
