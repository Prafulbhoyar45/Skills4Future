"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Mic, Square, X } from "lucide-react";
import * as React from "react";
import { useSpeechToText } from "@/hooks/useVoice";
import { cn } from "@/lib/utils";
import { useUiStore, type ChatLanguage } from "@/store";

const LABEL: Record<ChatLanguage, string> = { en: "English", hi: "हिन्दी", gu: "ગુજરાતી" };

/**
 * Floating push-to-talk mic. Click to listen (language-aware), see a live transcript with a wave
 * animation, and on end the recognised text is sent to the real chat. Falls back gracefully when
 * the browser has no SpeechRecognition — it never fakes a transcript.
 */
export function VoiceDock({ onSubmit, disabled }: { onSubmit: (text: string) => void; disabled?: boolean }) {
  const reduce = useReducedMotion();
  const language = useUiStore((s) => s.language);
  const voiceRequestId = useUiStore((s) => s.voiceRequestId);
  const { supported, listening, transcript, error, start, stop } = useSpeechToText(language);
  const [open, setOpen] = React.useState(false);
  const [unsupportedNote, setUnsupportedNote] = React.useState(false);

  const begin = React.useCallback(() => {
    if (!supported) {
      setUnsupportedNote(true);
      return;
    }
    setUnsupportedNote(false);
    setOpen(true);
    start((finalText) => {
      onSubmit(finalText);
      setOpen(false);
    });
  }, [supported, start, onSubmit]);

  // The homepage "Voice Chat" card increments voiceRequestId to start listening.
  const lastReq = React.useRef(voiceRequestId);
  React.useEffect(() => {
    if (voiceRequestId !== lastReq.current) {
      lastReq.current = voiceRequestId;
      if (!disabled) begin();
    }
  }, [voiceRequestId, disabled, begin]);

  const end = () => {
    stop();
    setOpen(false);
  };

  return (
    <div className="pointer-events-none absolute -top-2 right-4 z-20 flex -translate-y-full flex-col items-end gap-2">
      <AnimatePresence>
        {open && (
          <motion.div
            initial={reduce ? undefined : { opacity: 0, y: 8, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.96 }}
            className="pointer-events-auto w-72 rounded-2xl border bg-card/95 p-3 shadow-xl backdrop-blur-xl"
            role="status"
            aria-live="polite"
          >
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-xs font-medium">
                <span className="relative flex size-2.5">
                  <span className="absolute inline-flex size-full animate-ping rounded-full bg-primary/60" />
                  <span className="relative inline-flex size-2.5 rounded-full bg-primary" />
                </span>
                Listening · {LABEL[language]}
              </span>
              <button onClick={end} aria-label="Stop listening" className="rounded p-1 hover:bg-muted">
                <X className="size-3.5" />
              </button>
            </div>
            {/* wave animation */}
            <div className="mt-3 flex h-8 items-center justify-center gap-1" aria-hidden>
              {Array.from({ length: 9 }).map((_, i) => (
                <motion.span
                  key={i}
                  className="w-1 rounded-full bg-primary"
                  animate={reduce || !listening ? { height: 6 } : { height: [6, 20, 10, 24, 6] }}
                  transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.08, ease: "easeInOut" }}
                />
              ))}
            </div>
            <p className="mt-2 min-h-[2.5rem] rounded-lg bg-muted/40 px-2.5 py-1.5 text-sm" dir="auto">
              {transcript || <span className="text-muted-foreground">Speak now…</span>}
            </p>
            {error && <p className="mt-1 text-[11px] text-destructive">{error}</p>}
            <div className="mt-2 flex justify-end">
              <button
                onClick={end}
                className="inline-flex items-center gap-1.5 rounded-full bg-primary px-3 py-1 text-xs font-medium text-primary-foreground"
              >
                <Square className="size-3 fill-current" /> Stop &amp; send
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {unsupportedNote && !open && (
        <div className="pointer-events-auto max-w-[16rem] rounded-xl border bg-card/95 px-3 py-2 text-[11px] text-muted-foreground shadow-lg backdrop-blur">
          Voice input isn&apos;t supported in this browser. Try Chrome or Edge on desktop/Android.
        </div>
      )}

      <button
        type="button"
        onClick={open ? end : begin}
        disabled={disabled}
        aria-label={open ? "Stop voice input" : "Start voice input"}
        aria-pressed={open}
        title={supported ? "Voice input" : "Voice not supported in this browser"}
        className={cn(
          "pointer-events-auto flex size-11 items-center justify-center rounded-full shadow-lg transition-all",
          open
            ? "bg-destructive text-destructive-foreground"
            : "bg-primary text-primary-foreground hover:scale-105",
          !supported && "opacity-60",
        )}
      >
        {open ? <Square className="size-4 fill-current" /> : <Mic className="size-5" />}
      </button>
    </div>
  );
}
