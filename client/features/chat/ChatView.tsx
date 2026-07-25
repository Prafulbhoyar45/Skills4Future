"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui";
import { useChatStream } from "@/hooks";
import { newCorrelationId } from "@/lib/utils";
import { useChatStore, useUiStore } from "@/store";
import { MessageBubble, type ChatTurn } from "@/features/chat/MessageBubble";
import { MessageComposer } from "@/features/chat/MessageComposer";
import { SuggestedFollowups } from "@/features/chat/SuggestedFollowups";
import { TypingIndicator } from "@/features/chat/TypingIndicator";
import { VoiceDock } from "@/features/chat/VoiceDock";
import { WelcomeScreen } from "@/features/chat/WelcomeScreen";

/**
 * Chat experience container. Consumes the SSE stream from the API (via useChatStream) and renders
 * turns, live streaming, citations, confidence, follow-ups. Messages persist per-chat in the local
 * chat store. Contains NO AI logic — every value comes from the backend.
 */
export function ChatView({ chatId }: { chatId: string }) {
  const { state, send, cancel, reset } = useChatStream();
  const setMessages = useChatStore((s) => s.setMessages);
  const storedMessages = useChatStore((s) => s.chats.find((c) => c.id === chatId)?.messages);
  const language = useUiStore((s) => s.language);

  const [turns, setTurns] = React.useState<ChatTurn[]>([]);
  const [lastQuestion, setLastQuestion] = React.useState<string | null>(null);
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const turnsRef = React.useRef<ChatTurn[]>([]);
  React.useEffect(() => {
    turnsRef.current = turns;
  }, [turns]);

  // Load messages for the active chat when it changes.
  React.useEffect(() => {
    const initial = useChatStore.getState().chats.find((c) => c.id === chatId)?.messages ?? [];
    setTurns(initial);
    setLastQuestion(null);
    reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chatId]);

  const applyTurns = React.useCallback(
    (next: ChatTurn[]) => {
      setTurns(next);
      setMessages(chatId, next);
    },
    [chatId, setMessages],
  );

  // Auto-scroll to newest content.
  React.useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns, state.answer, state.isStreaming]);

  // Commit the assistant turn once a stream completes.
  const wasStreaming = React.useRef(false);
  React.useEffect(() => {
    if (wasStreaming.current && !state.isStreaming && state.answer) {
      applyTurns([
        ...turnsRef.current,
        {
          id: newCorrelationId(),
          role: "assistant",
          content: state.answer,
          citations: state.citations,
          confidence: state.confidence,
          abstained: state.abstained,
          answerSource: state.answerSource,
          messageId: state.messageId,
          createdAt: Date.now(),
        },
      ]);
      reset();
    }
    wasStreaming.current = state.isStreaming;
  }, [state, reset, applyTurns]);

  const handleSend = React.useCallback(
    (text: string) => {
      const t = text.trim();
      if (!t || state.isStreaming) return;
      applyTurns([...turnsRef.current, { id: newCorrelationId(), role: "user", content: t, createdAt: Date.now() }]);
      setLastQuestion(t);
      send(t, { conversationId: chatId, language });
    },
    [send, chatId, state.isStreaming, applyTurns, language],
  );

  const handleRegenerate = React.useCallback(() => {
    if (!lastQuestion || state.isStreaming) return;
    const copy = [...turnsRef.current];
    for (let i = copy.length - 1; i >= 0; i--) {
      if (copy[i]?.role === "assistant") {
        copy.splice(i, 1);
        break;
      }
    }
    applyTurns(copy);
    send(lastQuestion, { conversationId: chatId, language });
  }, [lastQuestion, state.isStreaming, send, chatId, applyTurns, language]);

  // Fallback: if the chat was cleared/renamed elsewhere and messages shrank, resync.
  React.useEffect(() => {
    if (!state.isStreaming && storedMessages && storedMessages.length !== turnsRef.current.length) {
      const active = useChatStore.getState().activeId;
      if (active === chatId && storedMessages.length < turnsRef.current.length) setTurns(storedMessages);
    }
  }, [storedMessages, state.isStreaming, chatId]);

  const isEmpty = turns.length === 0 && !state.isStreaming && !state.error;
  const lastAssistantIndex = (() => {
    for (let i = turns.length - 1; i >= 0; i--) if (turns[i]?.role === "assistant") return i;
    return -1;
  })();
  const showFollowups = !state.isStreaming && lastAssistantIndex === turns.length - 1 && turns.length > 0;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto">
        {isEmpty ? (
          <WelcomeScreen onPick={handleSend} />
        ) : (
          <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
            {turns.map((turn, i) => (
              <MessageBubble
                key={turn.id}
                turn={turn}
                isLast={i === lastAssistantIndex}
                onRegenerate={handleRegenerate}
              />
            ))}

            {state.isStreaming ? (
              state.answer ? (
                <MessageBubble turn={{ id: "streaming", role: "assistant", content: state.answer }} streaming />
              ) : (
                <TypingIndicator />
              )
            ) : null}

            {state.error ? (
              <div role="alert" className="flex items-start gap-3 rounded-2xl border border-destructive/30 bg-destructive/5 p-4">
                <AlertTriangle className="mt-0.5 size-5 shrink-0 text-destructive" aria-hidden />
                <div className="flex-1">
                  <p className="text-sm font-medium">Something went wrong</p>
                  <p className="mt-0.5 text-sm text-muted-foreground">
                    We couldn&apos;t complete that response. Please check your connection and try again.
                  </p>
                  <Button variant="outline" size="sm" className="mt-3" onClick={handleRegenerate} disabled={!lastQuestion}>
                    <RotateCcw className="size-3.5" /> Retry
                  </Button>
                </div>
              </div>
            ) : null}

            {showFollowups ? (
              <div className="pl-11">
                <SuggestedFollowups onPick={handleSend} />
              </div>
            ) : null}
          </div>
        )}
      </div>

      <div className="relative">
        <VoiceDock onSubmit={handleSend} disabled={state.isStreaming} />
        <MessageComposer onSend={handleSend} onCancel={cancel} isStreaming={state.isStreaming} />
      </div>
    </div>
  );
}
