import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

/** Skills4Future brand lockup: gradient mark + wordmark. Consistent across login/landing/shell. */
export function BrandMark({ className, size = 36 }: { className?: string; size?: number }) {
  return (
    <span
      className={cn(
        "s4f-brand-gradient inline-flex items-center justify-center rounded-xl text-white shadow-sm ring-1 ring-inset ring-white/20",
        className,
      )}
      style={{ width: size, height: size }}
      aria-hidden
    >
      <Sparkles style={{ width: size * 0.5, height: size * 0.5 }} strokeWidth={2.2} />
    </span>
  );
}

export function BrandLockup({
  className,
  markSize = 32,
  subtitle,
}: {
  className?: string;
  markSize?: number;
  subtitle?: string;
}) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <BrandMark size={markSize} />
      <div className="leading-tight">
        <div className="text-sm font-semibold tracking-tight">Skills4Future</div>
        <div className="text-[11px] text-muted-foreground">{subtitle ?? "AI Assistant"}</div>
      </div>
    </div>
  );
}
