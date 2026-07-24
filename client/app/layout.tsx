import type { Metadata } from "next";
import type { ReactNode } from "react";
import "../styles/globals.css";
import { AppProviders } from "@/providers";

export const metadata: Metadata = {
  title: "Skills4Future AI Assistant",
  description: "Grounded-or-abstain, citation-required assistant for the Skills4Future program.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen antialiased">
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
