"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Database,
  Eraser,
  Info,
  MessageSquare,
  MoreHorizontal,
  Pencil,
  PenSquare,
  Search,
  Settings as SettingsIcon,
  Trash2,
} from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import {
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  Input,
  Separator,
} from "@/components/ui";
import { BrandLockup } from "@/components/shared/Brand";
import { SettingsDialog } from "@/components/layout/SettingsDialog";
import { cn } from "@/lib/utils";
import { useAuthStore, useChatStore, useUiStore, type ChatSession } from "@/store";

export function Sidebar() {
  const open = useUiStore((s) => s.sidebarOpen);
  const router = useRouter();

  const chats = useChatStore((s) => s.chats);
  const activeId = useChatStore((s) => s.activeId);
  const createChat = useChatStore((s) => s.createChat);
  const setActive = useChatStore((s) => s.setActive);
  const renameChat = useChatStore((s) => s.renameChat);
  const clearMessages = useChatStore((s) => s.clearMessages);
  const deleteChat = useChatStore((s) => s.deleteChat);
  const restoreChat = useChatStore((s) => s.restoreChat);
  const deleteAll = useChatStore((s) => s.deleteAll);

  const [query, setQuery] = React.useState("");
  const [renaming, setRenaming] = React.useState<ChatSession | null>(null);
  const [confirmDelete, setConfirmDelete] = React.useState<ChatSession | null>(null);
  const [confirmAll, setConfirmAll] = React.useState(false);
  const [undo, setUndo] = React.useState<{ chat: ChatSession; index: number } | null>(null);
  const undoTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);

  if (!open) return null;

  const filtered = query.trim()
    ? chats.filter((c) => c.title.toLowerCase().includes(query.trim().toLowerCase()))
    : chats;

  const newChat = () => {
    createChat();
    router.push("/chat");
  };

  const doDelete = (chat: ChatSession) => {
    const index = chats.findIndex((c) => c.id === chat.id);
    deleteChat(chat.id);
    setConfirmDelete(null);
    setUndo({ chat, index: Math.max(0, index) });
    if (undoTimer.current) clearTimeout(undoTimer.current);
    undoTimer.current = setTimeout(() => setUndo(null), 6000);
  };

  const doUndo = () => {
    if (!undo) return;
    restoreChat(undo.chat, undo.index);
    setActive(undo.chat.id);
    setUndo(null);
  };

  return (
    <>
      <motion.nav
        aria-label="Primary"
        initial={{ opacity: 0, x: -8 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.25 }}
        className="hidden w-72 shrink-0 flex-col border-r bg-card/40 md:flex"
      >
        <div className="space-y-3 p-3">
          <BrandLockup className="px-1" />
          <Button onClick={newChat} className="w-full justify-start gap-2 rounded-xl" size="sm">
            <PenSquare className="size-4" /> New chat
          </Button>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search chats"
              aria-label="Search chats"
              className="h-9 rounded-xl pl-9 text-sm"
            />
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-2">
          <div className="flex items-center justify-between px-2 py-1.5">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              {query.trim() ? `Results (${filtered.length})` : "Recent chats"}
            </p>
            {chats.length > 0 ? (
              <button
                onClick={() => setConfirmAll(true)}
                className="text-[11px] text-muted-foreground transition-colors hover:text-destructive"
              >
                Clear all
              </button>
            ) : null}
          </div>

          {filtered.length === 0 ? (
            <div className="px-3 py-8 text-center text-xs text-muted-foreground">
              {query.trim() ? "No chats match your search." : "No chats yet — start a new one."}
            </div>
          ) : (
            <ul className="space-y-0.5">
              {filtered.map((c) => (
                <li key={c.id}>
                  <div
                    className={cn(
                      "group flex items-center gap-2 rounded-xl px-2.5 py-2 text-sm transition-colors",
                      c.id === activeId ? "bg-primary/12 text-brand-green-strong" : "hover:bg-accent",
                    )}
                  >
                    <button
                      onClick={() => {
                        setActive(c.id);
                        router.push("/chat");
                      }}
                      className="flex min-w-0 flex-1 items-center gap-2 text-left"
                    >
                      <MessageSquare className="size-4 shrink-0 opacity-70" />
                      <span className="truncate">{c.title}</span>
                    </button>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <button
                          aria-label="Chat options"
                          className="rounded-md p-1 text-muted-foreground opacity-0 transition group-hover:opacity-100 focus-visible:opacity-100 data-[state=open]:opacity-100"
                        >
                          <MoreHorizontal className="size-4" />
                        </button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onSelect={() => setRenaming(c)}>
                          <Pencil className="size-4" /> Rename
                        </DropdownMenuItem>
                        <DropdownMenuItem onSelect={() => clearMessages(c.id)}>
                          <Eraser className="size-4" /> Clear conversation
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onSelect={() => setConfirmDelete(c)}
                          className="text-destructive focus:text-destructive"
                        >
                          <Trash2 className="size-4" /> Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-2 p-3">
          <div className="flex items-center gap-2.5 rounded-xl border bg-background/60 px-3 py-2.5">
            <span className="relative flex size-2.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-success/60" />
              <span className="relative inline-flex size-2.5 rounded-full bg-success" />
            </span>
            <div className="min-w-0 flex-1 leading-tight">
              <div className="flex items-center gap-1.5 text-xs font-medium">
                <Database className="size-3.5 text-muted-foreground" /> Knowledge Base
              </div>
              <div className="text-[11px] text-muted-foreground">Version 1 · Active</div>
            </div>
          </div>
          <Separator />
          <RoleAwareNav />
          <div className="flex items-center gap-1">
            <AboutButton />
            <SettingsDialog
              trigger={
                <Button variant="ghost" size="sm" className="flex-1 justify-start gap-2 text-muted-foreground">
                  <SettingsIcon className="size-4" /> Settings
                </Button>
              }
            />
          </div>
        </div>
      </motion.nav>

      {/* Rename dialog */}
      <RenameDialog
        chat={renaming}
        onClose={() => setRenaming(null)}
        onSave={(title) => {
          if (renaming) renameChat(renaming.id, title);
          setRenaming(null);
        }}
      />

      {/* Delete confirmation */}
      <Dialog open={!!confirmDelete} onOpenChange={(o) => !o && setConfirmDelete(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete chat?</DialogTitle>
            <DialogDescription>
              &ldquo;{confirmDelete?.title}&rdquo; will be removed. You can undo this right after.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmDelete(null)}>Cancel</Button>
            <Button variant="destructive" onClick={() => confirmDelete && doDelete(confirmDelete)}>
              <Trash2 className="size-4" /> Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete all confirmation */}
      <Dialog open={confirmAll} onOpenChange={setConfirmAll}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete all chats?</DialogTitle>
            <DialogDescription>
              This permanently removes every conversation on this device. This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmAll(false)}>Cancel</Button>
            <Button
              variant="destructive"
              onClick={() => {
                deleteAll();
                setConfirmAll(false);
                createChat();
              }}
            >
              <Trash2 className="size-4" /> Delete all
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Undo snackbar */}
      <AnimatePresence>
        {undo ? (
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
            className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-xl border bg-card px-4 py-2.5 shadow-lg"
            role="status"
          >
            <span className="text-sm">Chat deleted</span>
            <Button size="sm" variant="ghost" className="h-7 text-brand-green-strong" onClick={doUndo}>
              Undo
            </Button>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </>
  );
}

function RenameDialog({
  chat,
  onClose,
  onSave,
}: {
  chat: ChatSession | null;
  onClose: () => void;
  onSave: (title: string) => void;
}) {
  const [value, setValue] = React.useState("");
  React.useEffect(() => {
    if (chat) setValue(chat.title);
  }, [chat]);
  return (
    <Dialog open={!!chat} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Rename chat</DialogTitle>
          <DialogDescription>Give this conversation a memorable name.</DialogDescription>
        </DialogHeader>
        <Input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && value.trim() && onSave(value)}
          autoFocus
          aria-label="Chat name"
        />
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={() => value.trim() && onSave(value)} disabled={!value.trim()}>Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/**
 * Role-aware primary navigation. Restores reachability of the `/admin` route, which exists
 * (`app/(admin)/admin`) but had no entry point after the sidebar was rebuilt. Admin links are
 * rendered ONLY for administrators — the server remains the authority (RBAC is enforced by the
 * API); this is navigation affordance, not an authorization control.
 */
function RoleAwareNav() {
  const roles = useAuthStore((s) => s.user?.roles) ?? [];
  const isAdmin = roles.some((r) => String(r).toLowerCase() === "administrator");
  return (
    <nav aria-label="Primary" className="flex flex-col gap-1 py-1">
      <a
        href="/chat"
        className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm text-muted-foreground hover:bg-accent hover:text-foreground"
      >
        <MessageSquare className="size-4" /> Chat
      </a>
      {isAdmin ? (
        <a
          href="/admin"
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <Database className="size-4" /> Administration
        </a>
      ) : null}
    </nav>
  );
}

function AboutButton() {
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" className="flex-1 justify-start gap-2 text-muted-foreground">
          <Info className="size-4" /> About
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>About Skills4Future</DialogTitle>
          <DialogDescription>
            The Skills4Future AI Assistant helps trainers get instant, grounded answers about
            programs, admissions, curriculum, internships, capstone projects, schedules, and FAQs.
          </DialogDescription>
        </DialogHeader>
        <p className="text-sm text-muted-foreground">
          Every answer is retrieved from the official Skills4Future knowledge base and returned with
          source citations and a confidence indicator — it never guesses.
        </p>
      </DialogContent>
    </Dialog>
  );
}
