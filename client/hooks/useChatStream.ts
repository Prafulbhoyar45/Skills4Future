"use client";

import * as React from "react";
import { newCorrelationId } from "@/lib/utils";
import { streamChat } from "@/services";
import type { AnswerOutcome, AnswerSource, Citation, SSEEvent } from "@/types/api";

/**
 * Chat streaming hook (AICD §5). Consumes the SSE stream from the API and accumulates the
 * rendered state. Contains NO AI logic — it only assembles what the server streams
 * (token deltas, citations, confidence). Supports cancel.
 */
export interface ChatStreamState {
  isStreaming: boolean;
  answer: string;
  citations: Citation[];
  confidence: number | null;
  outcome: AnswerOutcome | null;
  abstained: boolean;
  abstentionReason: string | null;
  answerSource: AnswerSource;
  messageId: string | null;
  error: string | null;
}

const INITIAL: ChatStreamState = {
  isStreaming: false,
  answer: "",
  citations: [],
  confidence: null,
  outcome: null,
  abstained: false,
  abstentionReason: null,
  answerSource: "knowledge_base",
  messageId: null,
  error: null,
};

export function useChatStream() {
  const [state, setState] = React.useState<ChatStreamState>(INITIAL);
  const abortRef = React.useRef<(() => void) | null>(null);

  const cancel = React.useCallback(() => {
    abortRef.current?.();
    abortRef.current = null;
    setState((s) => ({ ...s, isStreaming: false }));
  }, []);

  const send = React.useCallback(
    (content: string, opts?: { conversationId?: string | null; language?: string | null }) => {
      cancel();
      setState({ ...INITIAL, isStreaming: true });

      abortRef.current = streamChat(
        "/chat/stream",
        {
          content,
          conversation_id: opts?.conversationId ?? null,
          language: opts?.language ?? null,
          client_message_id: newCorrelationId(),
        },
        {
          onEvent: (evt: SSEEvent) => setState((prev) => reduce(prev, evt)),
          onError: (err) =>
            setState((prev) => ({ ...prev, isStreaming: false, error: String(err) })),
          onDone: () => setState((prev) => ({ ...prev, isStreaming: false })),
        },
      );
    },
    [cancel],
  );

  const reset = React.useCallback(() => setState(INITIAL), []);

  return { state, send, cancel, reset };
}

function reduce(state: ChatStreamState, evt: SSEEvent): ChatStreamState {
  switch (evt.event) {
    case "token": {
      const { delta } = evt.data as { delta: string };
      return { ...state, answer: state.answer + delta };
    }
    case "metadata": {
      const d = evt.data as { answer_source?: AnswerSource };
      return { ...state, answerSource: d.answer_source ?? "knowledge_base" };
    }
    case "citations": {
      const { citations } = evt.data as { citations: Citation[] };
      return { ...state, citations: citations ?? [] };
    }
    case "confidence": {
      const d = evt.data as { confidence: number; abstained: boolean; reason: string | null };
      return { ...state, confidence: d.confidence, abstained: d.abstained, abstentionReason: d.reason };
    }
    case "done": {
      const d = evt.data as { outcome: AnswerOutcome; message_id: string };
      return { ...state, isStreaming: false, outcome: d.outcome, messageId: d.message_id };
    }
    case "error": {
      const d = evt.data as { message?: string };
      return { ...state, isStreaming: false, error: d.message ?? "stream error" };
    }
    default:
      return state;
  }
}
