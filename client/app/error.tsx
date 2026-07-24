"use client";
import { Button } from "@/components/ui";

export default function GlobalError({ reset }: { error: Error; reset: () => void }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center" role="alert">
      <p className="text-5xl font-bold">500</p>
      <p className="text-muted-foreground">Something went wrong on our side.</p>
      <Button onClick={reset}>Try again</Button>
    </div>
  );
}
