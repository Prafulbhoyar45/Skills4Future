/** Route + query-key constants (single source; no magic strings). */
export const routes = {
  login: "/login",
  chat: "/chat",
  conversation: (id: string) => `/chat?c=${id}`,
  knowledge: "/knowledge",
  admin: "/admin",
  unauthorized: "/unauthorized",
  forbidden: "/forbidden",
} as const;

export const queryKeys = {
  conversations: ["conversations"] as const,
  messages: (id: string) => ["conversations", id, "messages"] as const,
  documents: ["documents"] as const,
  document: (id: string) => ["documents", id] as const,
  documentVersions: (id: string) => ["documents", id, "versions"] as const,
  kbVersions: ["kb-versions"] as const,
  adminConfig: ["admin", "config"] as const,
  adminProviders: ["admin", "providers"] as const,
  adminEvaluation: ["admin", "evaluation"] as const,
  adminMetrics: ["admin", "metrics"] as const,
  adminFlags: ["admin", "feature-flags"] as const,
  health: ["health"] as const,
  version: ["version"] as const,
} as const;
