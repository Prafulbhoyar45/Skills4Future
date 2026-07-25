import { create } from "zustand";

type Theme = "light" | "dark" | "system";
/** Supported answer languages — backed by the multilingual RAG pipeline (EN/HI/GU). */
export type ChatLanguage = "en" | "hi" | "gu";

interface UiState {
  theme: Theme;
  sidebarOpen: boolean;
  language: ChatLanguage;
  /** Monotonic counter; incrementing it asks the voice dock to start listening. */
  voiceRequestId: number;
  setTheme: (theme: Theme) => void;
  setLanguage: (language: ChatLanguage) => void;
  requestVoice: () => void;
  toggleSidebar: () => void;
  setSidebar: (open: boolean) => void;
  hydrateTheme: () => void;
}

const THEME_KEY = "s4f.theme";
const LANG_KEY = "s4f.language";

export const useUiStore = create<UiState>((set) => ({
  theme: "light", // premium light theme is the default; users can switch to dark/system
  sidebarOpen: true,
  language: "en",
  voiceRequestId: 0,
  requestVoice: () => set((s) => ({ voiceRequestId: s.voiceRequestId + 1 })),
  setTheme: (theme) => {
    if (typeof window !== "undefined") window.localStorage.setItem(THEME_KEY, theme);
    set({ theme });
  },
  setLanguage: (language) => {
    if (typeof window !== "undefined") window.localStorage.setItem(LANG_KEY, language);
    set({ language });
  },
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setSidebar: (open) => set({ sidebarOpen: open }),
  hydrateTheme: () => {
    if (typeof window === "undefined") return;
    const stored = window.localStorage.getItem(THEME_KEY) as Theme | null;
    if (stored) set({ theme: stored });
    const lang = window.localStorage.getItem(LANG_KEY) as ChatLanguage | null;
    if (lang === "en" || lang === "hi" || lang === "gu") set({ language: lang });
  },
}));
