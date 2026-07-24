"use client";
import { Card, CardContent, CardHeader, CardTitle, Skeleton, StatusIndicator, Table, TableBody, TableCell, TableHead, TableHeader, TableRow, Badge } from "@/components/ui";
import {
  useAdminConfig, useEvaluationStatus, useFeatureFlags, useHealth, useMetricsSummary, useProviderStatus, useVersion,
} from "@/hooks";

function toStatus(s: string): "up" | "degraded" | "down" | "unknown" {
  return s === "up" || s === "degraded" || s === "down" ? s : "unknown";
}

/** Read-only administration dashboard (AICD §4.6–§4.10). No infra mutation. */
export function AdminDashboard() {
  const health = useHealth();
  const version = useVersion();
  const config = useAdminConfig();
  const providers = useProviderStatus();
  const flags = useFeatureFlags();
  const metrics = useMetricsSummary();
  const evaluation = useEvaluationStatus();

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-semibold">Administration</h1>
        <p className="text-sm text-muted-foreground">Read-only system status and configuration.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Health</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {health.isLoading ? <Skeleton className="h-16" /> : (
              <>
                <StatusIndicator status={toStatus(health.data?.status ?? "unknown")} label={`Overall: ${health.data?.status}`} />
                <ul className="space-y-1 text-sm">
                  {health.data?.components.map((c) => (
                    <li key={c.name} className="flex items-center justify-between">
                      <span>{c.name}</span><StatusIndicator status={toStatus(c.status)} />
                    </li>
                  ))}
                </ul>
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Version & configuration</CardTitle></CardHeader>
          <CardContent className="space-y-1 text-sm">
            {version.data ? <p>{version.data.name} v{version.data.version} ({version.data.environment})</p> : <Skeleton className="h-5" />}
            {config.data ? (
              <ul className="text-muted-foreground">
                <li>API: {config.data.api_version}</li>
                <li>LLM provider: {config.data.llm_provider}</li>
                <li>Embedding provider: {config.data.embedding_provider}</li>
                <li>Formats: {config.data.supported_formats.join(", ")}</li>
              </ul>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>LLM providers</CardTitle></CardHeader>
          <CardContent>
            {providers.isLoading ? <Skeleton className="h-16" /> : (
              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-2">Active: <Badge>{providers.data?.active_provider}</Badge></div>
                <ul className="space-y-1">
                  {providers.data?.providers.map((p) => (
                    <li key={p.provider} className="flex items-center justify-between">
                      <span>{p.provider}</span><StatusIndicator status={p.healthy ? "up" : "down"} />
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Feature flags</CardTitle></CardHeader>
          <CardContent>
            {flags.isLoading ? <Skeleton className="h-16" /> : (
              <ul className="space-y-1 text-sm">
                {flags.data?.map((f) => (
                  <li key={f.flag} className="flex items-center justify-between">
                    <span>{f.flag}</span><Badge variant={f.enabled ? "success" : "outline"}>{f.enabled ? "on" : "off"}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>AI evaluation</CardTitle></CardHeader>
          <CardContent className="space-y-1 text-sm">
            {evaluation.data ? (
              <>
                <p>Golden cases: {evaluation.data.golden_cases}</p>
                <p>Regression cases: {evaluation.data.regression_cases}</p>
                <p className="text-muted-foreground">{evaluation.data.note}</p>
              </>
            ) : <Skeleton className="h-16" />}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Metrics</CardTitle></CardHeader>
          <CardContent>
            {metrics.isLoading ? <Skeleton className="h-16" /> : (
              <Table>
                <TableHeader><TableRow><TableHead>Counter</TableHead><TableHead>Value</TableHead></TableRow></TableHeader>
                <TableBody>
                  {Object.entries(metrics.data?.counters ?? {}).slice(0, 8).map(([k, v]) => (
                    <TableRow key={k}><TableCell className="truncate font-mono text-xs">{k}</TableCell><TableCell>{v}</TableCell></TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
