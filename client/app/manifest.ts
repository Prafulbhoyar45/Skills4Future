import type { MetadataRoute } from "next";

/**
 * PWA manifest (Part 14). Served by Next at /manifest.webmanifest and auto-linked in <head>.
 * Icons reference an SVG mark (scales to any size). Dedicated PNG / maskable / apple-touch-icon
 * assets require design files and are a documented pre-launch asset task (see SAFE_AREA_SUPPORT_REPORT).
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Skills4Future AI Assistant",
    short_name: "Skills4Future",
    description:
      "Grounded-or-abstain, citation-required AI assistant for the Skills4Future program.",
    start_url: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#ffffff",
    theme_color: "#7AC70C",
    icons: [
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" },
    ],
  };
}
