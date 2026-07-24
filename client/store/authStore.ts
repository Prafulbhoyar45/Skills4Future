import { create } from "zustand";
import { tokenStorage } from "@/store/tokenStorage";
import type { Role } from "@/types/api";

/**
 * Authentication store (client state). Holds the decoded principal + token accessor.
 * NO auth business logic — it stores what the backend issued and exposes role/permission
 * *hints* for role-aware navigation. The server remains the authority (routes re-check).
 */

export interface SessionUser {
  subject: string;
  roles: Role[];
}

interface AuthState {
  user: SessionUser | null;
  isAuthenticated: boolean;
  setSession: (token: string, user: SessionUser) => void;
  clear: () => void;
  hydrate: () => void;
}

function decodeJwt(token: string): SessionUser | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1] ?? "")) as {
      sub?: string;
      roles?: string[];
    };
    if (!payload.sub) return null;
    return { subject: payload.sub, roles: (payload.roles ?? []) as Role[] };
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  setSession: (token, user) => {
    tokenStorage.set(token);
    set({ user, isAuthenticated: true });
  },
  clear: () => {
    tokenStorage.clear();
    set({ user: null, isAuthenticated: false });
  },
  hydrate: () => {
    const token = tokenStorage.get();
    const user = token ? decodeJwt(token) : null;
    set({ user, isAuthenticated: !!user });
  },
}));

/** Role hint for role-aware nav (server enforces the real check). */
export function hasRole(user: SessionUser | null, role: Role): boolean {
  return !!user?.roles.includes(role);
}
