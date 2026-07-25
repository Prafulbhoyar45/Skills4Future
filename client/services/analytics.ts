/** Admin analytics API client (transport only). Admin-gated on the server. */
import { apiClient } from "@/services/apiClient";

export type AnalyticsRange = "today" | "7d" | "30d" | "all";

export interface WhatsAppStatus {
  connection: { status: string };
  webhook: { verify_token_set: boolean; app_secret_set: boolean };
  phone_number: { id: string | null; set: boolean };
  access_token_set: boolean;
  api_base_url: string;
}

export interface DashboardData {
  range: string;
  channels: {
    conversations_by_channel: Record<string, number>;
    messages_by_channel: Record<string, number>;
  };
  lms: { provider: string; connected: boolean; engagement: Record<string, number> };
  overview: {
    total_conversations: number;
    total_messages: number;
    total_users: number;
    today_conversations: number;
    today_messages: number;
    avg_conversation_length: number | null;
    avg_response_time_ms: number | null;
  };
  language: { counts: Record<string, number>; trend: { day: string; lang: string; n: number }[] };
  chat_type: Record<string, number | null>;
  documents: null | Record<string, unknown>;
  provider: {
    requests_by_provider: Record<string, number>;
    requests_by_model: Record<string, number>;
    failures: number | null;
    failovers: number | null;
    avg_latency_ms: number | null;
  };
  knowledge_base: {
    avg_citation_count: number | null;
    grounded_responses: number;
    general_ai_responses: number;
    abstained_responses: number;
    rejected_responses: number;
    most_used_sources: { title: string; count: number }[];
    most_asked: { question: string; count: number }[];
  };
  security: null | Record<string, number>;
  user_activity: {
    daily_active_users: number;
    weekly_active_users: number;
    avg_chats_per_user: number | null;
    avg_messages_per_user: number | null;
  };
  performance: null | Record<string, number>;
}

export interface HealthData {
  backend: { status: string };
  database: { status: string };
  vector_store: { status: string; vectors: number | null };
  knowledge_base: { status: string; active_version: number | null; embedding_space: string | null };
  embedding_provider: { status: string; provider: string; model: string; detail: string | null };
  llm_provider: { provider: string; chat_model: string; circuit_breakers: Record<string, unknown> };
}

export const getDashboard = (range: AnalyticsRange) =>
  apiClient.get<DashboardData>(`/analytics/dashboard?range=${range}`);

export const getHealth = () => apiClient.get<HealthData>(`/analytics/health`);

export const getWhatsAppStatus = () => apiClient.get<WhatsAppStatus>(`/whatsapp/status`);
