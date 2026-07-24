/** @type {import('next').NextConfig} */
// Next.js config (client is an independent deploy — HLD / SIDA §8).
// Security headers are set at the edge/platform in the Infra phase (SIDA §6); a
// minimal baseline is declared here. No rewrites/proxies to the API in Phase 2.1.
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
