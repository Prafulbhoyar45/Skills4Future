"use client";

import { motion, AnimatePresence } from "framer-motion";
import { BookText, ChevronDown } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/utils";
import { CitationCard } from "@/features/chat/CitationCard";
import type { Citation } from "@/types/api";

/** Inline, collapsible list of the sources that grounded an answer. */
export function SourcesAccordion({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = React.useState(false);
  if (!citations || citations.length === 0) return null;
  return (
    <div className="mt-3 rounded-xl border bg-muted/20">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center gap-2 px-3 py-2 text-left text-xs font-medium"
      >
        <BookText className="size-4 text-primary" aria-hidden />
        {citations.length} source{citations.length === 1 ? "" : "s"}
        <span className="text-muted-foreground">grounded this answer</span>
        <ChevronDown className={cn("ml-auto size-4 text-muted-foreground transition-transform", open && "rotate-180")} />
      </button>
      <AnimatePresence initial={false}>
        {open ? (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="grid gap-2 p-3 pt-0 sm:grid-cols-2">
              {citations.map((c, i) => (
                <CitationCard key={c.chunk_id ?? i} citation={c} index={i} />
              ))}
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
