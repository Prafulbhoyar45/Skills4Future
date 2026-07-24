import { cn } from "@/lib/utils";

type Status = "up" | "degraded" | "down" | "unknown";
const COLORS: Record<Status, string> = {
  up: "bg-success", degraded: "bg-warning", down: "bg-destructive", unknown: "bg-muted-foreground",
};

export function StatusIndicator({ status, label }: { status: Status; label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm">
      <span className={cn("inline-block size-2.5 rounded-full", COLORS[status])} aria-hidden />
      <span className="sr-only">{status}</span>
      {label ?? status}
    </span>
  );
}
