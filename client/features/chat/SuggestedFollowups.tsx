"use client";

import { motion } from "framer-motion";
import { Sparkles } from "lucide-react";
import { FOLLOWUP_PROMPTS } from "@/features/chat/prompts";

/** Suggested follow-up prompts after an answer. Helper prompts (not model-generated). */
export function SuggestedFollowups({
  onPick,
  prompts = FOLLOWUP_PROMPTS,
}: {
  onPick: (prompt: string) => void;
  prompts?: string[];
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="mt-3"
    >
      <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
        <Sparkles className="size-3.5" /> Suggested follow-ups
      </div>
      <div className="flex flex-wrap gap-2">
        {prompts.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => onPick(p)}
            className="rounded-full border bg-card px-3 py-1.5 text-xs font-medium text-foreground/80 transition-colors hover:border-primary/40 hover:bg-primary/5 hover:text-primary"
          >
            {p}
          </button>
        ))}
      </div>
    </motion.div>
  );
}
