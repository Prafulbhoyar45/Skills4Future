"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants";
import { knowledgeService } from "@/services";
import type { ApprovalActionRequest, RegisterDocumentRequest } from "@/types/api";

export function useDocument(id: string) {
  return useQuery({ queryKey: queryKeys.document(id), queryFn: () => knowledgeService.getDocument(id) });
}
export function useDocumentVersions(id: string) {
  return useQuery({ queryKey: queryKeys.documentVersions(id), queryFn: () => knowledgeService.listVersions(id) });
}
export function useKbVersions() {
  return useQuery({ queryKey: queryKeys.kbVersions, queryFn: knowledgeService.listKbVersions });
}
export function useRegisterDocument() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RegisterDocumentRequest) => knowledgeService.register(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.documents }),
  });
}
export function useTransitionVersion(documentId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: { versionId: string; body: ApprovalActionRequest }) =>
      knowledgeService.transition(vars.versionId, vars.body),
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.documentVersions(documentId) }),
  });
}
export function useCreateKbVersion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => knowledgeService.createKbVersion(),
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.kbVersions }),
  });
}
