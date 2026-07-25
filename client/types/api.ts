/**
 * API contract types (AICD §11).
 *
 * These MIRROR the backend DTOs (Phase 2.6). They are the single frontend source of truth —
 * no duplication across features. Once the OpenAPI source of truth is authored in
 * `shared-contracts/`, these SHOULD be replaced by generated types (`@contracts/*`) so the
 * client and server cannot drift (AICD §1). Until then, this file is the typed contract.
 *
 * The frontend NEVER computes AI values (citations/confidence/etc.) — it only renders what
 * the API returns.
 */

export type Role = "student" | "trainer" | "administrator" | "stakeholder" | "support_agent";

export type AnswerOutcome = "answered" | "abstained" | "refused";

/** Hybrid Chat Mode: where an answer came from. General-AI answers never carry citations. */
export type AnswerSource = "knowledge_base" | "general_ai";

/** Canonical error envelope (AICD §12) — unchanged across the platform. */
export interface ErrorEnvelope {
  code: string;
  message: string;
  category: string;
  correlation_id: string;
  trace_id?: string;
  retryable: boolean;
  details?: Array<{ field: string; code: string; message: string }>;
}

// ---- Chat (AICD §4.3) ----
export interface ChatRequest {
  content: string;
  language?: string | null;
  conversation_id?: string | null;
  client_message_id: string;
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  kb_version_id: string;
  rank?: number | null;
}

export interface ChatResponse {
  outcome: AnswerOutcome;
  answer: string;
  language: string;
  confidence: number;
  answer_source: AnswerSource;
  citations: Citation[];
  kb_version_id?: string | null;
  prompt_version?: string | null;
  model?: string | null;
  provider?: string | null;
  abstained: boolean;
  abstention_reason?: string | null;
  conversation_id?: string | null;
  message_id?: string | null;
  correlation_id?: string | null;
}

export interface ChatFeedbackRequest {
  message_id: string;
  rating: "up" | "down";
  comment?: string | null;
}

export interface ConversationSchema {
  id: string;
  title?: string | null;
  language?: string | null;
  status: string;
  created_at: string;
}

export interface MessageSchema {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sequence: number;
  outcome?: string | null;
  confidence?: number | null;
  created_at: string;
}

// ---- Knowledge (AICD §4.4/§4.5) ----
export interface RegisterDocumentRequest {
  title: string;
  content_type: string;
  language: string;
  role_scopes: Role[];
  tags: string[];
  source_authority?: string | null;
  content_base64: string;
}

export interface RegistrationResultSchema {
  status: "registered" | "duplicate" | "rejected";
  document_id?: string | null;
  document_version_id?: string | null;
  errors: string[];
}

export interface DocumentSchema {
  id: string;
  title: string;
  source_format: string;
  storage_ref?: string | null;
  created_at: string;
}

export interface DocumentVersionSchema {
  id: string;
  kb_version_id: string;
  state: string;
  approved_at?: string | null;
}

export interface KBVersionSchema {
  id: string;
  version_number: number;
  is_active: boolean;
  created_at: string;
}

export type ApprovalAction = "submit_for_review" | "approve" | "reject" | "archive";

export interface ApprovalActionRequest {
  action: ApprovalAction;
  reason?: string | null;
}

export interface UploadInitResponse {
  reservation_id: string;
  max_file_size_bytes: number;
  supported_formats: string[];
}

// ---- Admin (AICD §4.6–§4.10) ----
export interface ConfigMetadata {
  environment: string;
  api_version: string;
  llm_provider: string;
  embedding_provider: string;
  supported_formats: string[];
}

export interface ProviderStatusList {
  active_provider: string;
  fallbacks: string[];
  providers: Array<{ provider: string; healthy: boolean; detail?: string | null }>;
}

export interface EvaluationStatus {
  golden_cases: number;
  regression_cases: number;
  note: string;
}

export interface FeatureFlag {
  flag: string;
  enabled: boolean;
}

export interface MetricsSummary {
  counters: Record<string, number>;
  histograms: Record<string, { count: number; sum: number }>;
}

export interface HealthResponse {
  status: string;
  components: Array<{ name: string; status: string; detail?: string | null }>;
}

export interface VersionResponse {
  name: string;
  version: string;
  api_version: string;
  environment: string;
}

// ---- SSE streaming events (AICD §5) ----
export type SSEEventName =
  | "open"
  | "token"
  | "metadata"
  | "citations"
  | "confidence"
  | "cost"
  | "done"
  | "error";

export interface SSEEvent<T = unknown> {
  event: SSEEventName;
  data: T;
}
