import { BrandMark } from "@/components/shared/Brand";

/** Assistant "thinking" indicator with animated dots. */
export function TypingIndicator() {
  return (
    <div className="flex gap-3" role="status" aria-label="Assistant is thinking">
      <BrandMark size={32} className="mt-0.5 shrink-0" />
      <div className="flex items-center gap-1.5 rounded-2xl rounded-tl-md border bg-card px-4 py-3.5 s4f-elevate-sm">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="size-2 rounded-full bg-brand-green-strong/70"
            style={{ animation: "s4f-typing 1.2s ease-in-out infinite", animationDelay: `${i * 0.18}s` }}
          />
        ))}
      </div>
    </div>
  );
}
