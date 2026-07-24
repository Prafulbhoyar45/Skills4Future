"use client";

import { create } from "zustand";
import type { ChatTurn } from "@/features/chat/MessageBubble";

export interface ChatSession {
  id: string;
  title: string;
  messages: ChatTurn[];
  createdAt: number;
  updatedAt: number;
}

interface ChatState {
  chats: ChatSession[];
  activeId: string | null;
  hydrated: boolean;
  hydrate: () => void;
  createChat: () => string;
  ensureActive: () => string;
  setActive: (id: string) => void;
  deleteChat: (id: string) => ChatSession | null;
  restoreChat: (chat: ChatSession, index: number) => void;
  deleteAll: () => void;
  renameChat: (id: string, title: string) => void;
  clearMessages: (id: string) => void;
  setMessages: (id: string, messages: ChatTurn[]) => void;
  getActive: () => ChatSession | null;
}

const KEY = "s4f.chats.v1";

function uid(): string {
  const c = globalThis.crypto;
  if (c?.randomUUID) return c.randomUUID();
  // RFC4122 v4 fallback (valid UUID so it is accepted as conversation_id by the API).
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (ch) => {
    const r = (Math.random() * 16) | 0;
    const v = ch === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

function persist(state: Pick<ChatState, "chats" | "activeId">) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ chats: state.chats, activeId: state.activeId }));
  } catch {
    /* ignore quota errors */
  }
}

function titleFrom(messages: ChatTurn[]): string {
  const firstUser = messages.find((m) => m.role === "user");
  if (!firstUser) return "New chat";
  const t = firstUser.content.trim().replace(/\s+/g, " ");
  return t.length > 42 ? `${t.slice(0, 42)}…` : t || "New chat";
}

export const useChatStore = create<ChatState>((set, get) => ({
  chats: [],
  activeId: null,
  hydrated: false,

  hydrate: () => {
    if (get().hydrated || typeof window === "undefined") return;
    try {
      const raw = window.localStorage.getItem(KEY);
      if (raw) {
        const data = JSON.parse(raw) as { chats: ChatSession[]; activeId: string | null };
        set({ chats: data.chats ?? [], activeId: data.activeId ?? null, hydrated: true });
        return;
      }
    } catch {
      /* fall through */
    }
    set({ hydrated: true });
  },

  createChat: () => {
    const id = uid();
    const now = Date.now();
    const chat: ChatSession = { id, title: "New chat", messages: [], createdAt: now, updatedAt: now };
    const chats = [chat, ...get().chats];
    set({ chats, activeId: id });
    persist({ chats, activeId: id });
    return id;
  },

  ensureActive: () => {
    const { activeId, chats } = get();
    if (activeId && chats.some((c) => c.id === activeId)) return activeId;
    if (chats.length > 0) {
      set({ activeId: chats[0]!.id });
      return chats[0]!.id;
    }
    return get().createChat();
  },

  setActive: (id) => {
    set({ activeId: id });
    persist({ chats: get().chats, activeId: id });
  },

  deleteChat: (id) => {
    const { chats, activeId } = get();
    const index = chats.findIndex((c) => c.id === id);
    if (index === -1) return null;
    const removed = chats[index]!;
    const next = chats.filter((c) => c.id !== id);
    const nextActive = activeId === id ? (next[0]?.id ?? null) : activeId;
    set({ chats: next, activeId: nextActive });
    persist({ chats: next, activeId: nextActive });
    return removed;
  },

  restoreChat: (chat, index) => {
    const chats = [...get().chats];
    chats.splice(Math.min(index, chats.length), 0, chat);
    set({ chats });
    persist({ chats, activeId: get().activeId });
  },

  deleteAll: () => {
    set({ chats: [], activeId: null });
    persist({ chats: [], activeId: null });
  },

  renameChat: (id, title) => {
    const clean = title.trim().slice(0, 80) || "Untitled chat";
    const chats = get().chats.map((c) => (c.id === id ? { ...c, title: clean, updatedAt: Date.now() } : c));
    set({ chats });
    persist({ chats, activeId: get().activeId });
  },

  clearMessages: (id) => {
    const chats = get().chats.map((c) =>
      c.id === id ? { ...c, messages: [], title: "New chat", updatedAt: Date.now() } : c,
    );
    set({ chats });
    persist({ chats, activeId: get().activeId });
  },

  setMessages: (id, messages) => {
    const chats = get().chats.map((c) => {
      if (c.id !== id) return c;
      const title = c.title === "New chat" ? titleFrom(messages) : c.title;
      return { ...c, messages, title, updatedAt: Date.now() };
    });
    set({ chats });
    persist({ chats, activeId: get().activeId });
  },

  getActive: () => {
    const { chats, activeId } = get();
    return chats.find((c) => c.id === activeId) ?? null;
  },
}));
