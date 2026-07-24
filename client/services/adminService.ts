import { apiClient } from "@/services/apiClient";
import type {
  ConfigMetadata, EvaluationStatus, FeatureFlag, HealthResponse, MetricsSummary,
  ProviderStatusList, VersionResponse,
} from "@/types/api";

/** Administration API wrappers (AICD §4.6–§4.10). Read-only. */
export const adminService = {
  health: () => apiClient.get<HealthResponse>("/health"),
  version: () => apiClient.get<VersionResponse>("/version"),
  config: () => apiClient.get<ConfigMetadata>("/admin/config"),
  providers: () => apiClient.get<ProviderStatusList>("/admin/providers"),
  evaluation: () => apiClient.get<EvaluationStatus>("/admin/evaluation"),
  metrics: () => apiClient.get<MetricsSummary>("/admin/metrics"),
  featureFlags: () => apiClient.get<FeatureFlag[]>("/admin/feature-flags"),
};
