import * as React from "react";
import { cn } from "@/lib/utils";
export function Skeleton({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-lg bg-muted",
        "after:absolute after:inset-0 after:-translate-x-full after:bg-gradient-to-r after:from-transparent after:via-foreground/[0.06] after:to-transparent after:content-['']",
        "motion-safe:after:[animation:s4f-shimmer_1.6s_infinite]",
        className,
      )}
      aria-hidden
      {...props}
    />
  );
}
