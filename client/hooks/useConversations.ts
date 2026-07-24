"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants";
import { chatService } from "@/services";
import type { ChatFeedbackRequest } from "@/types/api";

export function useConversations() {
  return useQuery({ queryKey: queryKeys.conversations, queryFn: chatService.listConversations });
}

export function useMessages(conversationId: string | null) {
  return useQuery({
    queryKey: conversationId ? queryKeys.messages(conversationId) : ["messages", "none"],
    queryFn: () => chatService.listMessages(conversationId as string),
    enabled: !!conversationId,
  });
}

export function useSendFeedback() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: ChatFeedbackRequest) => chatService.feedback(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.conversations }),
  });
}
