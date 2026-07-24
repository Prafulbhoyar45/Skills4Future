"use client";
import { useRouter } from "next/navigation";
import * as React from "react";
import { FullPageSpinner } from "@/components/layout/LoadingBoundary";
import { useAuth } from "@/hooks";
import { hasRole } from "@/store";
import type { Role } from "@/types/api";

/** Client-side route guard. The SERVER remains the authority — this is UX gating only. */
export function ProtectedRoute({ children, requireRole }: { children: React.ReactNode; requireRole?: Role }) {
  const router = useRouter();
  const { isAuthenticated, user } = useAuth();
  const [ready, setReady] = React.useState(false);

  React.useEffect(() => {
    if (!isAuthenticated) { router.replace("/login"); return; }
    if (requireRole && !hasRole(user, requireRole)) { router.replace("/forbidden"); return; }
    setReady(true);
  }, [isAuthenticated, user, requireRole, router]);

  if (!ready) return <FullPageSpinner />;
  return <>{children}</>;
}
