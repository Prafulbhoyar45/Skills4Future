import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "../styles/globals.css";
import { AppProviders } from "@/providers";

export const metadata: Metadata = {
  title: "Skills4Future AI Assistant",
  description: "Grounded-or-abstain, citation-required assistant for the Skills4Future program.",
  applicationName: "Skills4Future",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Skills4Future",
  },
  formatDetection: { telephone: false },
};

// Explicit viewport enables `viewport-fit=cover` (required for env(safe-area-inset-*) to resolve)
// and a theme-color that adapts to light/dark. `maximumScale` is intentionally omitted so users
// can pinch-zoom (accessibility — do not disable zoom).
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#0f1a13" },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-dvh antialiased">
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
