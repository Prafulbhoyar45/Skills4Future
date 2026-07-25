"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  BookText,
  Database,
  FileText,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import * as React from "react";
import { Markdown } from "@/components/shared/Markdown";
import {
  chatDocument,
  deleteDocument,
  listDocuments,
  summarizeDocument,
  uploadDocument,
  type DocumentAnswer,
  type DocumentCitation,
  type UploadedDocument,
} from "@/services/documents";
import { cn } from "@/lib/utils";
import { useUiStore } from "@/store";

const ACCEPT = ".pdf,.docx,.txt,.md,.markdown,.pptx";

interface Turn {
  id: string;
  role: "user" | "assistant";
  content: string;
  answer?: DocumentAnswer;
}

/** Full AI Document Workspace — upload, ask, summarize. Wired to the verified /document-workspace API. */
export function DocumentWorkspace({ open, onClose }: { open: boolean; onClose: () => void }) {
  const reduce = useReducedMotion();
  const language = useUiStore((s) => s.language);
  const [docs, setDocs] = React.useState<UploadedDocument[]>([]);
  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [busy, setBusy] = React.useState(false);
  const [uploading, setUploading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [dragOver, setDragOver] = React.useState(false);
  const [includeKb, setIncludeKb] = React.useState(false);
  const [turns, setTurns] = React.useState<Turn[]>([]);
  const [q, setQ] = React.useState("");
  const fileRef = React.useRef<HTMLInputElement>(null);
  const scrollRef = React.useRef<HTMLDivElement>(null);

  const refresh = React.useCallback(async () => {
    try {
      const { documents } = await listDocuments();
      setDocs(documents);
      setSelected((prev) => {
        const ids = new Set(documents.map((d) => d.document_id));
        const next = new Set([...prev].filter((id) => ids.has(id)));
        if (next.size === 0 && documents.length) documents.forEach((d) => next.add(d.document_id));
        return next;
      });
    } catch (e) {
      setError(String((e as Error).message ?? e));
    }
  }, []);

  React.useEffect(() => {
    if (open) void refresh();
  }, [open, refresh]);

  React.useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns, busy]);

  const doUpload = React.useCallback(
    async (files: FileList | File[]) => {
      setError(null);
      setUploading(true);
      try {
        for (const file of Array.from(files)) {
          const uploaded = await uploadDocument(file);
          setSelected((prev) => new Set(prev).add(uploaded.document_id));
        }
        await refresh();
      } catch (e) {
        setError(String((e as Error).message ?? e));
      } finally {
        setUploading(false);
      }
    },
    [refresh],
  );

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files?.length) void doUpload(e.dataTransfer.files);
  };

  const toggle = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });

  const remove = async (id: string) => {
    try {
      await deleteDocument(id);
      await refresh();
    } catch (e) {
      setError(String((e as Error).message ?? e));
    }
  };

  const ask = React.useCallback(
    async (question: string) => {
      const text = question.trim();
      if (!text || busy || !docs.length) return;
      setQ("");
      setError(null);
      const uid = crypto.randomUUID();
      setTurns((t) => [...t, { id: uid, role: "user", content: text }]);
      setBusy(true);
      try {
        const ans = await chatDocument({
          question: text,
          document_ids: selected.size ? [...selected] : null,
          language,
          include_knowledge_base: includeKb,
        });
        setTurns((t) => [...t, { id: crypto.randomUUID(), role: "assistant", content: ans.answer, answer: ans }]);
      } catch (e) {
        setError(String((e as Error).message ?? e));
      } finally {
        setBusy(false);
      }
    },
    [busy, docs.length, selected, language, includeKb],
  );

  const quick = async (style: "executive" | "key_points" | "action_items", label: string) => {
    if (busy || !docs.length) return;
    setError(null);
    setTurns((t) => [...t, { id: crypto.randomUUID(), role: "user", content: label }]);
    setBusy(true);
    try {
      const ans = await summarizeDocument({
        document_ids: selected.size ? [...selected] : null,
        language,
        style,
      });
      setTurns((t) => [...t, { id: crypto.randomUUID(), role: "assistant", content: ans.answer, answer: ans }]);
    } catch (e) {
      setError(String((e as Error).message ?? e));
    } finally {
      setBusy(false);
    }
  };

  if (!open) return null;

  return (
    <AnimatePresence>
      <motion.div
        className="fixed inset-0 z-50 flex items-center justify-center bg-background/70 p-2 backdrop-blur-sm sm:p-6"
        initial={reduce ? undefined : { opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        role="dialog"
        aria-modal="true"
        aria-label="AI Document Workspace"
      >
        <motion.div
          initial={reduce ? undefined : { opacity: 0, scale: 0.98, y: 8 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
          className="flex h-full max-h-[92vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border bg-card shadow-2xl"
        >
          {/* header */}
          <div className="flex items-center justify-between border-b px-4 py-3">
            <div className="flex items-center gap-2">
              <span className="flex size-8 items-center justify-center rounded-lg bg-gradient-to-br from-[hsl(var(--brand-green)/0.2)] to-[hsl(var(--brand-blue)/0.16)] text-brand-green-strong">
                <FileText className="size-4" />
              </span>
              <div>
                <h2 className="text-sm font-semibold">AI Document Workspace</h2>
                <p className="text-[11px] text-muted-foreground">
                  Upload a document and ask grounded questions — cited, never mixed with the KB unless you choose.
                </p>
              </div>
            </div>
            <button onClick={onClose} aria-label="Close" className="rounded-md p-1.5 hover:bg-muted">
              <X className="size-4" />
            </button>
          </div>

          <div className="grid min-h-0 flex-1 grid-cols-1 md:grid-cols-[260px_1fr]">
            {/* left: documents */}
            <aside className="flex min-h-0 flex-col gap-3 border-b p-3 md:border-b-0 md:border-r">
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(true);
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={onDrop}
                onClick={() => fileRef.current?.click()}
                className={cn(
                  "flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-4 text-center transition-colors",
                  dragOver ? "border-primary bg-primary/5" : "border-border hover:border-primary/50",
                )}
              >
                {uploading ? (
                  <Loader2 className="size-5 animate-spin text-primary" />
                ) : (
                  <Upload className="size-5 text-muted-foreground" />
                )}
                <p className="mt-1.5 text-xs font-medium">
                  {uploading ? "Uploading & indexing…" : "Drop a file or click"}
                </p>
                <p className="text-[10px] text-muted-foreground">PDF · DOCX · TXT · MD · PPTX</p>
                <input
                  ref={fileRef}
                  type="file"
                  accept={ACCEPT}
                  multiple
                  className="hidden"
                  onChange={(e) => e.target.files && doUpload(e.target.files)}
                />
              </div>

              <div className="min-h-0 flex-1 space-y-1.5 overflow-y-auto">
                {docs.length === 0 && (
                  <p className="px-1 py-4 text-center text-xs text-muted-foreground">No documents yet.</p>
                )}
                {docs.map((d) => (
                  <div
                    key={d.document_id}
                    className={cn(
                      "group flex items-center gap-2 rounded-lg border p-2 transition-colors",
                      selected.has(d.document_id) ? "border-primary/40 bg-primary/5" : "hover:bg-muted",
                    )}
                  >
                    <input
                      type="checkbox"
                      checked={selected.has(d.document_id)}
                      onChange={() => toggle(d.document_id)}
                      aria-label={`Include ${d.name ?? d.filename}`}
                      className="accent-[hsl(var(--brand-green))]"
                    />
                    <button className="min-w-0 flex-1 text-left" onClick={() => toggle(d.document_id)}>
                      <p className="truncate text-xs font-medium">{d.name ?? d.filename}</p>
                      <p className="text-[10px] text-muted-foreground">
                        {d.format.toUpperCase()} · {d.pages}p · {d.chunks} chunks
                        {d.scanned_image_only ? " · needs OCR" : ""}
                      </p>
                    </button>
                    <button
                      onClick={() => remove(d.document_id)}
                      aria-label="Delete"
                      className="opacity-100 transition-opacity hover:text-destructive sm:opacity-0 sm:group-hover:opacity-100"
                    >
                      <Trash2 className="size-3.5" />
                    </button>
                  </div>
                ))}
              </div>

              <div className="space-y-1.5">
                <p className="px-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                  Quick actions
                </p>
                {([
                  ["executive", "Executive summary"],
                  ["key_points", "Key points"],
                  ["action_items", "Action items"],
                ] as const).map(([style, label]) => (
                  <button
                    key={style}
                    disabled={busy || !docs.length}
                    onClick={() => quick(style, label)}
                    className="flex w-full items-center gap-2 rounded-lg border px-2.5 py-1.5 text-left text-xs font-medium transition-colors hover:border-primary/40 hover:bg-primary/5 disabled:opacity-50"
                  >
                    <Sparkles className="size-3.5 text-primary" /> {label}
                  </button>
                ))}
                <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs">
                  <input type="checkbox" checked={includeKb} onChange={(e) => setIncludeKb(e.target.checked)} className="accent-[hsl(var(--brand-green))]" />
                  <Database className="size-3.5 text-muted-foreground" /> Also use Knowledge Base
                </label>
              </div>
            </aside>

            {/* center: chat */}
            <section className="flex min-h-0 flex-col">
              <div ref={scrollRef} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
                {turns.length === 0 && (
                  <div className="flex h-full flex-col items-center justify-center px-6 text-center">
                    <span className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[hsl(var(--brand-green)/0.18)] to-[hsl(var(--brand-blue)/0.14)] text-brand-green-strong">
                      <FileText className="size-6" />
                    </span>
                    <p className="text-sm font-semibold">
                      {docs.length ? "Ask anything about your document" : "Upload a document to begin"}
                    </p>
                    <p className="mt-1 max-w-xs text-xs leading-relaxed text-muted-foreground">
                      {docs.length
                        ? "Every answer is grounded in your file and returned with page-level citations — never mixed with the knowledge base unless you choose."
                        : "Drop a PDF, DOCX, TXT, MD, or PPTX on the left, then ask questions or generate a summary."}
                    </p>
                  </div>
                )}
                {turns.map((t) =>
                  t.role === "user" ? (
                    <div key={t.id} className="flex justify-end">
                      <div className="max-w-[85%] rounded-2xl rounded-tr-md bg-primary px-3.5 py-2 text-sm text-primary-foreground">
                        {t.content}
                      </div>
                    </div>
                  ) : (
                    <div key={t.id} className="max-w-[92%]">
                      {t.answer && <SourceBadge answer={t.answer} />}
                      <div className="mt-1.5 text-[15px] leading-7">
                        <Markdown content={t.content} />
                      </div>
                      {t.answer && t.answer.citations.length > 0 && (
                        <Citations citations={t.answer.citations} kb={t.answer.kb_citations.length} />
                      )}
                    </div>
                  ),
                )}
                {busy && (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Loader2 className="size-4 animate-spin" /> Thinking…
                  </div>
                )}
              </div>

              {error && (
                <div role="alert" className="mx-4 mb-2 rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-xs text-destructive">
                  {error}
                </div>
              )}

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  ask(q);
                }}
                className="border-t p-3"
              >
                <div className="flex items-end gap-2 rounded-2xl border bg-background p-2 pl-3 focus-within:border-primary/40">
                  <textarea
                    value={q}
                    onChange={(e) => setQ(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        ask(q);
                      }
                    }}
                    rows={1}
                    disabled={!docs.length}
                    placeholder={docs.length ? "Ask about your document…" : "Upload a document to begin"}
                    aria-label="Ask about your document"
                    className="max-h-32 flex-1 resize-none bg-transparent py-1.5 text-sm outline-none placeholder:text-muted-foreground disabled:opacity-50"
                  />
                  <button
                    type="submit"
                    disabled={!q.trim() || busy || !docs.length}
                    aria-label="Send"
                    className="flex size-8 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground disabled:opacity-40"
                  >
                    <Send className="size-4" />
                  </button>
                </div>
              </form>
            </section>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

function SourceBadge({ answer }: { answer: DocumentAnswer }) {
  const combined = answer.source === "combined";
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium",
        combined
          ? "bg-violet-500/12 text-violet-700 dark:text-violet-300"
          : "bg-amber-500/12 text-amber-700 dark:text-amber-300",
      )}
      title={
        combined
          ? "Grounded in BOTH your document and the Skills4Future knowledge base; each claim is labelled."
          : "Grounded in your uploaded document, with citations."
      }
    >
      <FileText className="size-3" />
      {combined ? "Combined (Document + Knowledge Base)" : "Uploaded Document"}
    </span>
  );
}

function Citations({ citations, kb }: { citations: DocumentCitation[]; kb: number }) {
  const [open, setOpen] = React.useState(false);
  return (
    <div className="mt-2 rounded-xl border bg-muted/20">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center gap-2 px-3 py-2 text-left text-xs font-medium"
      >
        <BookText className="size-3.5 text-primary" />
        {citations.length} document source{citations.length === 1 ? "" : "s"}
        {kb > 0 ? ` + ${kb} KB` : ""}
        <span className="ml-auto text-muted-foreground">{open ? "Hide" : "Show"}</span>
      </button>
      {open && (
        <div className="grid gap-1.5 p-3 pt-0">
          {citations.map((c, i) => (
            <div key={i} className="rounded-lg border bg-background p-2 text-xs">
              <p className="font-medium">{c.doc_name}</p>
              <p className="text-[11px] text-muted-foreground">
                {c.page != null ? `Page ${c.page}` : "—"}
                {c.section ? ` · ${c.section}` : ""} · {c.chunk_ref} · score {c.score.toFixed(2)}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
