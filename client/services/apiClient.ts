/**
 * REST API client (AICD §3/§12). Single funnel for all server calls.
 *
 * Responsibilities: base URL, auth interceptor (Bearer), correlation-id propagation, bounded
 * retry for idempotent GETs, and error normalization to the canonical ErrorEnvelope. Contains
 * NO business logic — transport only.
 */

import { env } from "@/lib/env";
import { newCorrelationId } from "@/lib/utils";
import type { ErrorEnvelope } from "@/types/api";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly envelope: ErrorEnvelope,
  ) {
    super(envelope.message);
    this.name = "ApiError";
  }

  get code(): string {
    return this.envelope.code;
  }
}

/** Auth token accessor — injected by the auth store so this module stays framework-free. */
let tokenProvider: () => string | null = () => null;
let onUnauthorized: () => void = () => {};

export function configureAuth(getToken: () => string | null, unauthorizedHandler: () => void): void {
  tokenProvider = getToken;
  onUnauthorized = unauthorizedHandler;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  retries?: number;
  signal?: AbortSignal;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, signal } = options;
  const retries = options.retries ?? (method === "GET" ? 2 : 0);
  const token = tokenProvider();

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-Correlation-Id": newCorrelationId(),
    "Accept-Language": typeof navigator !== "undefined" ? navigator.language : "en",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  let lastError: unknown;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(`${env.apiBaseUrl}${path}`, {
        method,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal,
        credentials: "include",
      });

      if (res.status === 401) {
        onUnauthorized();
      }
      if (!res.ok) {
        throw new ApiError(res.status, await parseError(res));
      }
      if (res.status === 204) return undefined as T;
      return (await res.json()) as T;
    } catch (err) {
      lastError = err;
      // Retry only transient network errors on idempotent GETs; never on ApiError 4xx.
      if (err instanceof ApiError || attempt >= retries) break;
      await sleep(200 * 2 ** attempt);
    }
  }
  throw lastError;
}

async function parseError(res: Response): Promise<ErrorEnvelope> {
  try {
    return (await res.json()) as ErrorEnvelope;
  } catch {
    return {
      code: `http.${res.status}`,
      message: res.statusText || "Request failed",
      category: "internal",
      correlation_id: res.headers.get("X-Correlation-Id") ?? "-",
      retryable: res.status >= 500,
    };
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

export const apiClient = {
  get: <T>(path: string, signal?: AbortSignal) => request<T>(path, { method: "GET", signal }),
  post: <T>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>(path, { method: "POST", body, signal }),
  patch: <T>(path: string, body?: unknown) => request<T>(path, { method: "PATCH", body }),
  del: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
