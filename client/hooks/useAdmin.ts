"use client";
import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants";
import { adminService } from "@/services";

export const useHealth = () => useQuery({ queryKey: queryKeys.health, queryFn: adminService.health, refetchInterval: 15_000 });
export const useVersion = () => useQuery({ queryKey: queryKeys.version, queryFn: adminService.version });
export const useAdminConfig = () => useQuery({ queryKey: queryKeys.adminConfig, queryFn: adminService.config });
export const useProviderStatus = () => useQuery({ queryKey: queryKeys.adminProviders, queryFn: adminService.providers });
export const useEvaluationStatus = () => useQuery({ queryKey: queryKeys.adminEvaluation, queryFn: adminService.evaluation });
export const useMetricsSummary = () => useQuery({ queryKey: queryKeys.adminMetrics, queryFn: adminService.metrics, refetchInterval: 15_000 });
export const useFeatureFlags = () => useQuery({ queryKey: queryKeys.adminFlags, queryFn: adminService.featureFlags });
