"use client";

import { motion } from "framer-motion";
import { Check, Copy, RotateCcw } from "lucide-react";
import * as React from "react";
import { Avatar, AvatarFallback, Button } from "@/components/ui";
import { BrandMark } from "@/components/shared/Brand";
import { Markdown } from "@/components/shared/Markdown";
import { ConfidenceIndicator } from "@/features/chat/ConfidenceIndicator";
import { FeedbackControls } from "@/features/chat/FeedbackControls";
import { SourcesAccordion } from "@/features/chat/SourcesAccordion";
import type { Citation } from "@/types/api";

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  confidence?: number | null;
  abstained?: boolean;
  messageId?: string | null;
  createdAt?: number;
}

function formatTime(ts?: number): string {
  if (!ts) return "";
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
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
        <div dir="auto" className="max-w-[85%] rounded-2xl rounded-tr-md bg-primary px-4 py-2.5 text-[15px] leading-7 text-primary-foreground shadow-sm">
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
        <div className="mb-1 flex items-center gap-2">
          <span className="text-sm font-semibold">Skills4Future</span>
          {turn.createdAt ? <span className="text-xs text-muted-foreground">{formatTime(turn.createdAt)}</span> : null}
        </div>

        <Markdown content={turn.content || (streaming ? "" : "")} />
        {streaming ? (
          <span className="ml-0.5 inline-block h-4 w-[3px] translate-y-0.5 animate-pulse rounded-full bg-primary align-middle" aria-hidden />
        ) : null}

        {!streaming ? (
          <>
            {turn.citations && turn.citations.length > 0 ? (
              <SourcesAccordion citations={turn.citations} />
            ) : null}

            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              <ConfidenceIndicator confidence={turn.confidence ?? null} abstained={!!turn.abstained} />
              <div className="flex items-center gap-0.5 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
                <Button variant="ghost" size="icon" className="size-7" onClick={copy} aria-label="Copy answer">
                  {copied ? <Check className="size-3.5 text-success" /> : <Copy className="size-3.5" />}
                </Button>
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
