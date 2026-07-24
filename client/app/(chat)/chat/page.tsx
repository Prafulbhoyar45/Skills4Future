"use client";
import * as React from "react";
import { AppShell, ProtectedRoute } from "@/components/layout";
import { ChatView } from "@/features/chat";
import { useChatStore } from "@/store";

export default function ChatPage() {
  const hydrate = useChatStore((s) => s.hydrate);
  const hydrated = useChatStore((s) => s.hydrated);
  const ensureActive = useChatStore((s) => s.ensureActive);
  const activeId = useChatStore((s) => s.activeId);
  const [chatId, setChatId] = React.useState<string | null>(null);

  React.useEffect(() => {
    hydrate();
  }, [hydrate]);

  React.useEffect(() => {
    if (hydrated) setChatId(ensureActive());
  }, [hydrated, ensureActive]);

  React.useEffect(() => {
    if (activeId) setChatId(activeId);
  }, [activeId]);

  return (
    <ProtectedRoute>
      <AppShell>{chatId ? <ChatView key={chatId} chatId={chatId} /> : null}</AppShell>
    </ProtectedRoute>
  );
}
