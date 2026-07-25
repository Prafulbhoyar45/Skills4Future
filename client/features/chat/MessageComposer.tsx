"use client";

import { ArrowUp, Square } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui";
import { cn } from "@/lib/utils";

/** Premium chat composer: auto-resizing input, Enter to send, Shift+Enter for newline. */
export function MessageComposer({
  onSend,
  onCancel,
  isStreaming,
  disabled,
}: {
  onSend: (text: string) => void;
  onCancel: () => void;
  isStreaming: boolean;
  disabled?: boolean;
}) {
  const [value, setValue] = React.useState("");
  const ref = React.useRef<HTMLTextAreaElement>(null);

  // Auto-resize to content (capped).
  React.useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "0px";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [value]);

  const submit = () => {
    const text = value.trim();
    if (!text || isStreaming || disabled) return;
    onSend(text);
    setValue("");
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="border-t bg-gradient-to-b from-transparent to-background px-4 pb-safe-4 pt-3">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
        className="mx-auto max-w-3xl"
      >
        <div
          className={cn(
            "s4f-glass s4f-focus-glow flex items-end gap-2 rounded-[28px] p-2 pl-4 shadow-sm transition-all",
          )}
        >
          <label htmlFor="composer" className="sr-only">
            Ask Skills4Future AI
          </label>
          <textarea
            id="composer"
            ref={ref}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask about programs, admissions, internships, capstone projects…"
            rows={1}
            disabled={disabled}
            aria-label="Message Skills4Future AI"
            className="max-h-[200px] flex-1 resize-none bg-transparent py-2 text-[15px] leading-6 outline-none placeholder:text-muted-foreground disabled:opacity-50"
          />
          {isStreaming ? (
            <Button type="button" variant="secondary" size="icon" className="size-11 shrink-0 rounded-xl sm:size-9" onClick={onCancel} aria-label="Stop generating">
              <Square className="size-4 fill-current" />
            </Button>
          ) : (
            <Button
              type="submit"
              size="icon"
              className="size-11 shrink-0 rounded-xl transition-transform duration-150 hover:scale-105 active:scale-95 sm:size-9"
              disabled={!value.trim() || disabled}
              aria-label="Send message"
            >
              <ArrowUp className="size-[18px]" strokeWidth={2.5} />
            </Button>
          )}
        </div>
        <p className="mt-2 text-center text-[11px] text-muted-foreground">
          Answers are grounded in the Skills4Future knowledge base. Press{" "}
          <kbd className="rounded border bg-muted px-1 font-sans">Enter</kbd> to send,{" "}
          <kbd className="rounded border bg-muted px-1 font-sans">Shift</kbd>+
          <kbd className="rounded border bg-muted px-1 font-sans">Enter</kbd> for a new line.
        </p>
      </form>
    </div>
  );
}
