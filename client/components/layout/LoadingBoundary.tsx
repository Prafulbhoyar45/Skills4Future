import * as React from "react";
import { Spinner } from "@/components/ui";

export function LoadingBoundary({ children, fallback }: { children: React.ReactNode; fallback?: React.ReactNode }) {
  return <React.Suspense fallback={fallback ?? <FullPageSpinner />}>{children}</React.Suspense>;
}
export function FullPageSpinner() {
  return (
    <div className="flex h-full items-center justify-center p-10" role="status" aria-live="polite">
      <Spinner className="size-6" /><span className="sr-only">Loading</span>
    </div>
  );
}
