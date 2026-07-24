"use client";
import { MessageSquare } from "lucide-react";
import Link from "next/link";
import { EmptyState, Skeleton } from "@/components/ui";
import { formatDate } from "@/lib/format";
import { routes } from "@/lib/constants";
import { useConversations } from "@/hooks";

export function ConversationHistory() {
  const { data, isLoading } = useConversations();
  if (isLoading) return <div className="space-y-2 p-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10" />)}</div>;
  if (!data || data.length === 0)
    return <EmptyState icon={MessageSquare} title="No conversations yet" description="Start chatting to build history." />;
  return (
    <ul className="space-y-1">
      {data.map((c) => (
        <li key={c.id}>
          <Link href={routes.conversation(c.id)} className="block rounded-md px-3 py-2 text-sm hover:bg-accent">
            <span className="line-clamp-1 font-medium">{c.title ?? "Conversation"}</span>
            <span className="text-xs text-muted-foreground">{formatDate(c.created_at)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
