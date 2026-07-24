/** Public runtime config. The client holds NO secrets (HLD §4). */
export const env = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1",
  environment: process.env.NEXT_PUBLIC_ENVIRONMENT ?? "development",
} as const;
