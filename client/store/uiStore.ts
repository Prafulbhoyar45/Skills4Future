import { create } from "zustand";

type Theme = "light" | "dark" | "system";

interface UiState {
  theme: Theme;
  sidebarOpen: boolean;
  setTheme: (theme: Theme) => void;
  toggleSidebar: () => void;
  setSidebar: (open: boolean) => void;
  hydrateTheme: () => void;
}

const THEME_KEY = "s4f.theme";

export const useUiStore = create<UiState>((set) => ({
  theme: "system",
  sidebarOpen: true,
  setTheme: (theme) => {
    if (typeof window !== "undefined") window.localStorage.setItem(THEME_KEY, theme);
    set({ theme });
  },
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setSidebar: (open) => set({ sidebarOpen: open }),
  hydrateTheme: () => {
    if (typeof window === "undefined") return;
    const stored = window.localStorage.getItem(THEME_KEY) as Theme | null;
    if (stored) set({ theme: stored });
  },
}));
