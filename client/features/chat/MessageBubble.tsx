"use client";

import { motion } from "framer-motion";
import { Check, Copy, Database, Pause, Play, RotateCcw, Sparkles, Square, Volume2 } from "lucide-react";
import * as React from "react";
import { useTextToSpeech } from "@/hooks/useVoice";
import { useUiStore } from "@/store";
import { Avatar, AvatarFallback, Button } from "@/components/ui";
import { BrandMark } from "@/components/shared/Brand";
import { Markdown } from "@/components/shared/Markdown";
import { ConfidenceIndicator } from "@/features/chat/ConfidenceIndicator";
import { FeedbackControls } from "@/features/chat/FeedbackControls";
import { SourcesAccordion } from "@/features/chat/SourcesAccordion";
import type { AnswerSource, Citation } from "@/types/api";

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  confidence?: number | null;
  abstained?: boolean;
  answerSource?: AnswerSource;
  messageId?: string | null;
  createdAt?: number;
}

function formatTime(ts?: number): string {
  if (!ts) return "";
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

/**
 * Hybrid Chat Mode source badge. Green = grounded Knowledge Base answer (carries citations);
 * blue = General AI answer from the model's own knowledge (no citations). The visual
 * distinction is deliberate so the two can never be confused at a glance.
 */
function SourceBadge({ source }: { source: AnswerSource }) {
  const isKb = source !== "general_ai";
  return (
    <div className="mt-2 inline-flex">
      <span
        className={
          isKb
            ? "inline-flex items-center gap-1 rounded-full bg-emerald-500/12 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-300"
            : "inline-flex items-center gap-1 rounded-full bg-sky-500/12 px-2 py-0.5 text-[11px] font-medium text-sky-700 dark:text-sky-300"
        }
        title={
          isKb
            ? "Answered from the Skills4Future knowledge base, with citations."
            : "Answered from the assistant's general knowledge — not the knowledge base, so no citations."
        }
      >
        {isKb ? <Database className="size-3" /> : <Sparkles className="size-3" />}
        {isKb ? "Knowledge Base" : "General AI"}
      </span>
    </div>
  );
}

/** Read the answer aloud (Web Speech API TTS), language-aware, with pause/resume/stop. Renders
 *  nothing if the browser has no speech synthesis — never a dead button. */
function ReadAloud({ text }: { text: string }) {
  const language = useUiStore((s) => s.language);
  const { supported, speaking, paused, speak, pause, resume, cancel } = useTextToSpeech();
  if (!supported || !text.trim()) return null;
  if (!speaking) {
    return (
      <Button variant="ghost" size="icon" className="size-7" onClick={() => speak(text, language)} aria-label="Read answer aloud">
        <Volume2 className="size-3.5" />
      </Button>
    );
  }
  return (
    <>
      <Button variant="ghost" size="icon" className="size-7" onClick={paused ? resume : pause} aria-label={paused ? "Resume" : "Pause"}>
        {paused ? <Play className="size-3.5" /> : <Pause className="size-3.5" />}
      </Button>
      <Button variant="ghost" size="icon" className="size-7" onClick={cancel} aria-label="Stop reading">
        <Square className="size-3.5 fill-current text-primary" />
      </Button>
    </>
  );
}

export function MessageBubble({
  turn,
  streaming,
  isLast,
  onRegenerate,
}: {
  turn: ChatTurn;
  streaming?: boolean;
  isLast?: boolean;
  onRegenerate?: () => void;
}) {
  const isUser = turn.role === "user";
  const [copied, setCopied] = React.useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(turn.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  if (isUser) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="flex justify-end gap-3"
      >
        <div dir="auto" className="max-w-[78%] rounded-2xl rounded-tr-md border border-[hsl(var(--brand-green)/0.22)] bg-[hsl(var(--brand-green)/0.12)] px-4 py-2.5 text-[15px] leading-7 text-foreground">
          {turn.content}
        </div>
        <Avatar className="size-8 shrink-0">
          <AvatarFallback className="bg-secondary text-xs font-medium text-secondary-foreground">You</AvatarFallback>
        </Avatar>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="group flex gap-3"
    >
      <BrandMark size={32} className="mt-0.5 shrink-0" />
      <div className="min-w-0 flex-1">
        <div className="mb-1.5 flex items-center gap-2">
          <span className="text-sm font-semibold">Skills4Future</span>
          {turn.createdAt ? <span className="text-xs text-muted-foreground">{formatTime(turn.createdAt)}</span> : null}
        </div>

        {/* Assistant answer card — white surface, soft elevation, generous typography. */}
        <div className="rounded-2xl rounded-tl-md border bg-card px-4 py-3 s4f-elevate-sm">
          <Markdown content={turn.content || (streaming ? "" : "")} />
          {streaming ? (
            <span
              className="ml-0.5 inline-block h-[1.15em] w-[3px] translate-y-[0.15em] animate-pulse rounded-full bg-primary align-middle"
              aria-hidden
            />
          ) : null}

          {/* Hybrid Chat Mode source badge — only assistant answers, never abstentions. */}
          {!streaming && !turn.abstained ? (
            <SourceBadge source={turn.answerSource ?? "knowledge_base"} />
          ) : null}

          {/* Citations belong to KB answers ONLY. A general-AI answer never carries them,
              and this guard makes that impossible to violate in the UI. */}
          {!streaming && turn.answerSource !== "general_ai" && turn.citations && turn.citations.length > 0 ? (
            <SourcesAccordion citations={turn.citations} />
          ) : null}
        </div>

        {!streaming ? (
          <>
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              <ConfidenceIndicator confidence={turn.confidence ?? null} abstained={!!turn.abstained} />
              {/* Always reachable on touch (no hover); hover-reveal only where a pointer exists. */}
              <div className="flex items-center gap-0.5 opacity-100 transition-opacity sm:opacity-0 sm:group-hover:opacity-100 sm:focus-within:opacity-100">
                <Button variant="ghost" size="icon" className="size-7" onClick={copy} aria-label="Copy answer">
                  {copied ? <Check className="size-3.5 text-success" /> : <Copy className="size-3.5" />}
                </Button>
                <ReadAloud text={turn.content} />
                {isLast && onRegenerate ? (
                  <Button variant="ghost" size="icon" className="size-7" onClick={onRegenerate} aria-label="Regenerate answer">
                    <RotateCcw className="size-3.5" />
                  </Button>
                ) : null}
                {turn.messageId ? <FeedbackControls messageId={turn.messageId} /> : null}
              </div>
            </div>
          </>
        ) : null}
      </div>
    </motion.div>
  );
}
