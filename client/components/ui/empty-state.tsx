import type { LucideIcon } from "lucide-react";
import type * as React from "react";
import { cn } from "@/lib/utils";

/**
 * Shared empty-state primitive. Intentional, on-brand, and never a blank panel: a gradient icon
 * tile, a clear title, an explanation, and an optional call-to-action. Consumers pass verified copy.
 */
export function EmptyState({
  icon: Icon, title, description, action, className,
}: {
  icon?: LucideIcon; title: string; description?: string; action?: React.ReactNode; className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed bg-muted/20 p-10 text-center",
        className,
      )}
    >
      {Icon ? (
        <span className="flex size-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[hsl(var(--brand-green)/0.18)] to-[hsl(var(--brand-blue)/0.14)] text-brand-green-strong">
          <Icon className="size-6" aria-hidden />
        </span>
      ) : null}
      <p className="font-semibold">{title}</p>
      {description ? (
        <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">{description}</p>
      ) : null}
      {action ? <div className="mt-1">{action}</div> : null}
    </div>
  );
}
