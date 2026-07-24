"use client";
import { Check, ThumbsDown, ThumbsUp } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui";
import { useSendFeedback, useToast } from "@/hooks";

export function FeedbackControls({ messageId }: { messageId: string }) {
  const { mutate, isPending } = useSendFeedback();
  const { toast } = useToast();
  const [sent, setSent] = React.useState<"up" | "down" | null>(null);

  const rate = (rating: "up" | "down") => {
    mutate({ message_id: messageId, rating }, {
      onSuccess: () => { setSent(rating); toast({ title: "Thanks for your feedback", variant: "success" }); },
      onError: () => toast({ title: "Could not record feedback", variant: "destructive" }),
    });
  };

  if (sent) return <span className="inline-flex items-center gap-1 text-xs text-muted-foreground"><Check className="size-3" /> Feedback recorded</span>;
  return (
    <div className="flex items-center gap-1">
      <Button variant="ghost" size="icon" disabled={isPending} onClick={() => rate("up")} aria-label="Helpful"><ThumbsUp className="size-3.5" /></Button>
      <Button variant="ghost" size="icon" disabled={isPending} onClick={() => rate("down")} aria-label="Not helpful"><ThumbsDown className="size-3.5" /></Button>
    </div>
  );
}
