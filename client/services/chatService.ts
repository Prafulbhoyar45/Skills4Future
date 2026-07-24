import { apiClient } from "@/services/apiClient";
import type {
  ChatFeedbackRequest, ChatRequest, ChatResponse, ConversationSchema, MessageSchema,
} from "@/types/api";

/** Chat API wrappers (AICD §4.3). Transport only — the API owns all AI logic. */
export const chatService = {
  send: (body: ChatRequest) => apiClient.post<ChatResponse>("/chat", body),
  feedback: (body: ChatFeedbackRequest) => apiClient.post<{ status: string }>("/chat/feedback", body),
  listConversations: () => apiClient.get<ConversationSchema[]>("/conversations"),
  listMessages: (id: string) => apiClient.get<MessageSchema[]>(`/conversations/${id}/messages`),
};
