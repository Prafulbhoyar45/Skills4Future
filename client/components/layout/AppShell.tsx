"use client";
import * as React from "react";
import { ErrorBoundary } from "@/components/layout/ErrorBoundary";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { useUiStore } from "@/store";

/** Global responsive application shell: skip-link + header + sidebar + main content. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const setSidebar = useUiStore((s) => s.setSidebar);
  // The sidebar defaults open (desktop inline). On mobile it renders as an overlay drawer, so it
  // must start CLOSED — otherwise it would cover the page on first load. Close it once on mount if
  // the viewport is below the md breakpoint.
  React.useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia("(max-width: 767px)").matches) {
      setSidebar(false);
    }
  }, [setSidebar]);

  // `h-dvh` (dynamic viewport height) avoids the mobile URL-bar 100vh jump that would otherwise
  // push the sticky composer under the browser chrome.
  return (
    <div className="flex h-dvh flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-primary focus:px-3 focus:py-1.5 focus:text-primary-foreground">
        Skip to content
      </a>
      <Header />
      <div className="flex min-h-0 flex-1">
        <Sidebar />
        <main id="main" className="flex min-h-0 min-w-0 flex-1 flex-col">
          <ErrorBoundary>{children}</ErrorBoundary>
        </main>
      </div>
    </div>
  );
}
