/**
 * Document Intelligence API client (transport only). JSON endpoints go through the shared
 * apiClient; upload uses a direct multipart fetch (apiClient is JSON-only) with the same Bearer
 * token. Talks to the verified `/document-workspace/*` backend.
 */
import { env } from "@/lib/env";
import { apiClient } from "@/services/apiClient";
import { tokenStorage } from "@/store";

export interface UploadedDocument {
  document_id: string;
  filename?: string;
  name?: string;
  format: string;
  pages: number;
  chunks: number;
  size_bytes?: number;
  language?: string | null;
  status: string;
  scanned_image_only: boolean;
  processing_time_ms?: number;
}

export interface DocumentCitation {
  doc_name: string;
  page: number | null;
  section: string | null;
  chunk_ref: string;
  score: number;
}

export interface DocumentAnswer {
  answer: string;
  source: "uploaded_document" | "combined";
  grounded: boolean;
  abstained: boolean;
  confidence: number;
  language: string;
  abstention_reason?: string | null;
  citations: DocumentCitation[];
  kb_citations: { chunk_id: string; document_id: string; kb_version_id?: string | null }[];
  provider?: string | null;
  model?: string | null;
}

const BASE = "/document-workspace";

export async function uploadDocument(file: File): Promise<UploadedDocument> {
  const form = new FormData();
  form.append("file", file);
  const token = tokenStorage.get();
  const res = await fetch(`${env.apiBaseUrl}${BASE}/upload`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form,
    credentials: "include",
  });
  if (!res.ok) {
    let detail = `Upload failed (${res.status})`;
    try {
      const j = await res.json();
      detail = j.detail ?? j.message ?? detail;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  return (await res.json()) as UploadedDocument;
}

export function listDocuments(): Promise<{ documents: UploadedDocument[] }> {
  return apiClient.get(`${BASE}`);
}

export function deleteDocument(id: string): Promise<void> {
  return apiClient.del(`${BASE}/${id}`);
}

export function chatDocument(body: {
  question: string;
  document_ids?: string[] | null;
  language?: string | null;
  include_knowledge_base?: boolean;
}): Promise<DocumentAnswer> {
  return apiClient.post(`${BASE}/chat`, body);
}

export function summarizeDocument(body: {
  document_ids?: string[] | null;
  language?: string | null;
  style: "executive" | "key_points" | "action_items";
}): Promise<DocumentAnswer> {
  return apiClient.post(`${BASE}/summarize`, body);
}
