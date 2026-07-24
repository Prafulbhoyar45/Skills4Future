"use client";

import { useRouter } from "next/navigation";
import * as React from "react";
import { configureAuth, configureSseAuth } from "@/services";
import { tokenStorage, useAuthStore } from "@/store";

/**
 * Auth bootstrap. Wires the framework-free API/SSE clients to the token store, hydrates the
 * session, and handles session expiry (401 → clear + redirect to login). NO auth business
 * logic — token issuance/validation is the backend's job.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const hydrate = useAuthStore((s) => s.hydrate);
  const clear = useAuthStore((s) => s.clear);

  React.useEffect(() => {
    const getToken = () => tokenStorage.get();
    const onUnauthorized = () => {
      clear();
      // Session expired / not authenticated → send to login (server is the authority).
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
        router.replace("/login");
      }
    };
    configureAuth(getToken, onUnauthorized);
    configureSseAuth(getToken, onUnauthorized);
    hydrate();
  }, [hydrate, clear, router]);

  return <>{children}</>;
}
