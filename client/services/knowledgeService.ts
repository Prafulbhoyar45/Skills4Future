import { apiClient } from "@/services/apiClient";
import type {
  ApprovalActionRequest, DocumentSchema, DocumentVersionSchema, KBVersionSchema,
  RegisterDocumentRequest, RegistrationResultSchema, UploadInitResponse,
} from "@/types/api";

/** Knowledge API wrappers (AICD §4.4/§4.5). Backend owns registration/parsing/versioning. */
export const knowledgeService = {
  initUpload: () => apiClient.post<UploadInitResponse>("/documents/init"),
  register: (body: RegisterDocumentRequest) => apiClient.post<RegistrationResultSchema>("/documents", body),
  getDocument: (id: string) => apiClient.get<DocumentSchema>(`/documents/${id}`),
  listVersions: (id: string) => apiClient.get<DocumentVersionSchema[]>(`/documents/${id}/versions`),
  transition: (versionId: string, body: ApprovalActionRequest) =>
    apiClient.post<DocumentVersionSchema>(`/document-versions/${versionId}/transition`, body),
  listKbVersions: () => apiClient.get<KBVersionSchema[]>("/kb-versions"),
  createKbVersion: () => apiClient.post<KBVersionSchema>("/kb-versions"),
};
