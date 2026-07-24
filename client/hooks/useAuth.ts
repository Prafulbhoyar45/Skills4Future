"use client";
import { useAuthStore } from "@/store";

/** Session accessor for components (client hint; server enforces authorization). */
export function useAuth() {
  const user = useAuthStore((s) => s.user);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const setSession = useAuthStore((s) => s.setSession);
  const clear = useAuthStore((s) => s.clear);
  return { user, isAuthenticated, setSession, clear };
}
