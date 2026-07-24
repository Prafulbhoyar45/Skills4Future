/**
 * SSE streaming client (AICD §5).
 *
 * The chat stream is a POST (with a request body), so EventSource (GET-only) cannot be used —
 * we POST and parse the `text/event-stream` response body ourselves. Emits typed events to the
 * caller and supports graceful cancellation via AbortSignal. NO AI logic — pure transport.
 */

import { env } from "@/lib/env";
import { newCorrelationId } from "@/lib/utils";
import type { SSEEvent, SSEEventName } from "@/types/api";

let tokenProvider: () => string | null = () => null;
let onUnauthorized: () => void = () => {};
export function configureSseAuth(
  getToken: () => string | null,
  unauthorizedHandler?: () => void,
): void {
  tokenProvider = getToken;
  if (unauthorizedHandler) onUnauthorized = unauthorizedHandler;
}

export interface StreamHandlers {
  onEvent: (event: SSEEvent) => void;
  onError?: (error: unknown) => void;
  onDone?: () => void;
}

/** Open an SSE POST stream. Returns an abort function for cancellation. */
export function streamChat(
  path: string,
  body: unknown,
  handlers: StreamHandlers,
): () => void {
  const controller = new AbortController();
  const token = tokenProvider();

  void (async () => {
    try {
      const res = await fetch(`${env.apiBaseUrl}${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
          "X-Correlation-Id": newCorrelationId(),
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify(body),
        signal: controller.signal,
        credentials: "include",
      });
      if (res.status === 401) {
        // Session expired / not authenticated → re-auth flow (clear + redirect to login),
        // mirroring the REST apiClient. Avoids a misleading "check your connection" error.
        onUnauthorized();
        return;
      }
      if (!res.ok || !res.body) {
        throw new Error(`stream failed: ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() ?? "";
        for (const block of blocks) {
          const event = parseBlock(block);
          if (event) handlers.onEvent(event);
        }
      }
      handlers.onDone?.();
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        handlers.onDone?.();
        return;
      }
      handlers.onError?.(err);
    }
  })();

  return () => controller.abort();
}

/** Parse one SSE block (exported for tests). */
export function parseBlock(block: string): SSEEvent | null {
  let name: SSEEventName | null = null;
  const dataLines: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith(":")) continue; // heartbeat comment
    if (line.startsWith("event:")) name = line.slice(6).trim() as SSEEventName;
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (!name) return null;
  const raw = dataLines.join("\n");
  try {
    return { event: name, data: raw ? JSON.parse(raw) : {} };
  } catch {
    return { event: name, data: raw };
  }
}
