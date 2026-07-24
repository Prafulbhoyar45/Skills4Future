"use client";

import { motion, AnimatePresence } from "framer-motion";
import { ChevronDown, FileText } from "lucide-react";
import * as React from "react";
import { Badge } from "@/components/ui";
import { cn } from "@/lib/utils";
import type { Citation } from "@/types/api";

/** Professional, expandable source citation card. Values come from the API (read-only). */
export function CitationCard({ citation, index }: { citation: Citation; index: number }) {
  const [open, setOpen] = React.useState(false);
  const doc = (citation.document_id ?? "—").slice(0, 8);
  const kb = (citation.kb_version_id ?? "—").slice(0, 8);
  return (
    <div className="overflow-hidden rounded-lg border bg-card transition-colors hover:border-primary/30">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center gap-3 p-3 text-left"
      >
        <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-primary/10 text-xs font-semibold text-primary">
          {index + 1}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex items-center gap-1.5 text-sm font-medium">
            <FileText className="size-3.5 text-muted-foreground" aria-hidden />
            Knowledge source
          </span>
          <span className="mt-0.5 block truncate text-xs text-muted-foreground">
            Skills4Future Knowledge Base · doc {doc}
          </span>
        </span>
        <ChevronDown className={cn("size-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-180")} />
      </button>
      <AnimatePresence initial={false}>
        {open ? (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden border-t bg-muted/30"
          >
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 p-3 text-xs">
              <dt className="text-muted-foreground">Document</dt>
              <dd className="truncate font-mono">{citation.document_id ?? "—"}</dd>
              <dt className="text-muted-foreground">Chunk</dt>
              <dd className="truncate font-mono">{citation.chunk_id ?? "—"}</dd>
              <dt className="text-muted-foreground">KB version</dt>
              <dd><Badge variant="secondary" className="font-mono text-[10px]">{kb}</Badge></dd>
            </dl>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
