"use client";

import { AlertTriangle } from "lucide-react";
import * as React from "react";
import { Skeleton } from "@/components/ui/skeleton";
import {
  getDashboard,
  getHealth,
  getWhatsAppStatus,
  type AnalyticsRange,
  type DashboardData,
  type HealthData,
  type WhatsAppStatus,
} from "@/services/analytics";
import { cn } from "@/lib/utils";

const RANGES: { key: AnalyticsRange; label: string }[] = [
  { key: "today", label: "Today" },
  { key: "7d", label: "Last 7 days" },
  { key: "30d", label: "Last 30 days" },
  { key: "all", label: "All time" },
];

const LANG_LABEL: Record<string, string> = { en: "English", hi: "Hindi", gu: "Gujarati", unknown: "Unknown" };
const PALETTE = ["hsl(var(--brand-green))", "hsl(var(--brand-blue))", "#f59e0b", "#94a3b8", "#a78bfa", "#f472b6"];

export function AnalyticsDashboard() {
  const [range, setRange] = React.useState<AnalyticsRange>("7d");
  const [data, setData] = React.useState<DashboardData | null>(null);
  const [health, setHealth] = React.useState<HealthData | null>(null);
  const [wa, setWa] = React.useState<WhatsAppStatus | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    Promise.all([getDashboard(range), getHealth(), getWhatsAppStatus()])
      .then(([d, h, w]) => {
        if (!alive) return;
        setData(d);
        setHealth(h);
        setWa(w);
      })
      .catch((e) => alive && setError(String(e?.message ?? e)))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [range]);

  return (
    <div className="mx-auto w-full max-w-6xl overflow-x-hidden px-4 py-6">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Analytics</h1>
          <p className="text-sm text-muted-foreground">Real data from the Skills4Future assistant. Admins only.</p>
        </div>
        <div className="inline-flex rounded-lg border bg-card/60 p-0.5 backdrop-blur" role="tablist" aria-label="Date range">
          {RANGES.map((r) => (
            <button
              key={r.key}
              role="tab"
              aria-selected={range === r.key}
              onClick={() => setRange(r.key)}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                range === r.key ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground",
              )}
            >
              {r.label}
            </button>
          ))}
        </div>
      </header>

      {loading && <DashboardSkeleton />}
      {error && !loading && (
        <div role="alert" className="flex items-start gap-2 rounded-xl border border-destructive/30 bg-destructive/5 p-4 text-sm">
          <AlertTriangle className="mt-0.5 size-4 text-destructive" /> Could not load analytics: {error}
        </div>
      )}

      {data && health && !loading && (
        <div className="animate-fade-in space-y-6">
          {/* 1. OVERVIEW */}
          <Section title="Overview">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              <Stat label="Conversations" value={data.overview.total_conversations} />
              <Stat label="Messages" value={data.overview.total_messages} />
              <Stat label="Users" value={data.overview.total_users} />
              <Stat label="Avg conversation length" value={data.overview.avg_conversation_length} suffix=" msgs" />
              <Stat label="Today · conversations" value={data.overview.today_conversations} />
              <Stat label="Today · messages" value={data.overview.today_messages} />
              <Stat label="Avg response time" value={data.overview.avg_response_time_ms} suffix=" ms" />
            </div>
          </Section>

          {/* 2. LANGUAGE + 3. CHAT TYPE */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Section title="Language">
              {sum(Object.values(data.language.counts)) === 0 ? (
                <Empty />
              ) : (
                <div className="flex items-center gap-5">
                  <Donut
                    segments={Object.entries(data.language.counts).map(([k, v], i) => ({
                      label: LANG_LABEL[k] ?? k,
                      value: v,
                      color: PALETTE[i % PALETTE.length] ?? "#94a3b8",
                    }))}
                  />
                  <BarList items={Object.entries(data.language.counts).map(([k, v]) => ({ label: LANG_LABEL[k] ?? k, value: v }))} />
                </div>
              )}
            </Section>

            <Section title="Chat type">
              <BarList
                items={[
                  { label: "Knowledge Base", value: num(data.chat_type.knowledge_base) },
                  { label: "General AI", value: num(data.chat_type.general_ai) },
                  { label: "Abstained", value: num(data.chat_type.abstained) },
                  { label: "Refused", value: num(data.chat_type.refused) },
                ]}
              />
              <p className="mt-2 text-[11px] text-muted-foreground">
                Ask-PDF / Combined chats are session-ephemeral and not stored — shown as unavailable.
              </p>
            </Section>
          </div>

          {/* 4. DOCUMENTS + 5. PROVIDER */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Section title="Documents">
              {data.documents == null ? <Empty note="Uploaded documents are processed in an ephemeral session workspace and are not persisted, so there is nothing to report yet." /> : <Empty />}
            </Section>
            <Section title="Providers">
              {sum(Object.values(data.provider.requests_by_provider)) === 0 ? (
                <Empty />
              ) : (
                <>
                  <BarList items={Object.entries(data.provider.requests_by_provider).map(([k, v]) => ({ label: k, value: v }))} />
                  <div className="mt-3 grid grid-cols-3 gap-2">
                    <Stat small label="Failures" value={data.provider.failures} />
                    <Stat small label="Failovers" value={data.provider.failovers} />
                    <Stat small label="Avg latency" value={data.provider.avg_latency_ms} suffix=" ms" />
                  </div>
                </>
              )}
            </Section>
          </div>

          {/* 6. KNOWLEDGE BASE */}
          <Section title="Knowledge Base">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
              <Stat label="Avg citations" value={data.knowledge_base.avg_citation_count} />
              <Stat label="Grounded" value={data.knowledge_base.grounded_responses} />
              <Stat label="General AI" value={data.knowledge_base.general_ai_responses} />
              <Stat label="Abstained" value={data.knowledge_base.abstained_responses} />
              <Stat label="Rejected" value={data.knowledge_base.rejected_responses} />
            </div>
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <Table title="Most-used sources" rows={data.knowledge_base.most_used_sources.map((s) => [s.title, String(s.count)])} empty="No citations yet." />
              <Table title="Most-asked questions" rows={data.knowledge_base.most_asked.map((q) => [q.question, String(q.count)])} empty="No questions yet." />
            </div>
          </Section>

          {/* 7. SECURITY + 9. PERFORMANCE */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Section title="Security">
              <Empty note="Runtime-Guard / injection events are logged operationally but not yet persisted to the analytics store — no fabricated counts are shown." />
            </Section>
            <Section title="Performance">
              <Empty note="Per-request latency is not yet persisted (provider usage table empty), so response-time metrics are unavailable." />
            </Section>
          </div>

          {/* 8. USER ACTIVITY */}
          <Section title="User activity">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Stat label="Daily active users" value={data.user_activity.daily_active_users} />
              <Stat label="Weekly active users" value={data.user_activity.weekly_active_users} />
              <Stat label="Avg chats / user" value={data.user_activity.avg_chats_per_user} />
              <Stat label="Avg messages / user" value={data.user_activity.avg_messages_per_user} />
            </div>
          </Section>

          {/* 10. SYSTEM HEALTH */}
          <Section title="System health">
            <div className="flex flex-wrap gap-2">
              <HealthPill label="Backend" status={health.backend.status} />
              <HealthPill label="Database" status={health.database.status} />
              <HealthPill label={`Vector store (${health.vector_store.vectors ?? "?"})`} status={health.vector_store.status} />
              <HealthPill label={`Knowledge Base v${health.knowledge_base.active_version ?? "?"}`} status={health.knowledge_base.status} />
              <HealthPill label={`Embeddings (${health.embedding_provider.model})`} status={health.embedding_provider.status} />
              <HealthPill label={`LLM (${health.llm_provider.chat_model})`} status="ok" />
            </div>
          </Section>

          {/* CHANNELS + WHATSAPP (Phase 7) */}
          <div className="grid gap-4 lg:grid-cols-2">
            <Section title="Channels">
              {sum(Object.values(data.channels.conversations_by_channel)) === 0 ? (
                <Empty />
              ) : (
                <div className="space-y-3">
                  <div>
                    <p className="mb-1 text-[11px] font-medium text-muted-foreground">Conversations by channel</p>
                    <BarList items={Object.entries(data.channels.conversations_by_channel).map(([k, v]) => ({ label: k, value: v }))} />
                  </div>
                  <div>
                    <p className="mb-1 text-[11px] font-medium text-muted-foreground">Messages by channel</p>
                    <BarList items={Object.entries(data.channels.messages_by_channel).map(([k, v]) => ({ label: k, value: v }))} />
                  </div>
                </div>
              )}
            </Section>

            <Section title="LMS">
              <div className="flex flex-wrap items-center gap-2">
                <HealthPill label={`Provider: ${data.lms.provider}`} status={data.lms.connected ? "ok" : "pending"} />
                <HealthPill label={data.lms.connected ? "Connected" : "Not connected"} status={data.lms.connected ? "ok" : "pending"} />
              </div>
              {Object.keys(data.lms.engagement).length === 0 ? (
                <p className="mt-2 text-[11px] text-muted-foreground">
                  No LMS connected — course/assignment/resource engagement metrics appear once an LMS provider is wired and used. No figures are fabricated.
                </p>
              ) : (
                <div className="mt-2">
                  <BarList items={Object.entries(data.lms.engagement).map(([k, v]) => ({ label: k, value: v }))} />
                </div>
              )}
            </Section>

            <Section title="WhatsApp">
              {wa ? (
                <div className="space-y-2">
                  <div className="flex flex-wrap gap-2">
                    <HealthPill label={`Connection: ${wa.connection.status}`} status={wa.connection.status === "configured" ? "ok" : "pending"} />
                    <HealthPill label="Webhook verify token" status={wa.webhook.verify_token_set ? "ok" : "pending"} />
                    <HealthPill label="App secret" status={wa.webhook.app_secret_set ? "ok" : "pending"} />
                    <HealthPill label={`Phone number ${wa.phone_number.set ? "set" : "unset"}`} status={wa.phone_number.set ? "ok" : "pending"} />
                    <HealthPill label={`Access token ${wa.access_token_set ? "set" : "unset"}`} status={wa.access_token_set ? "ok" : "pending"} />
                  </div>
                  {wa.connection.status !== "configured" && (
                    <p className="text-[11px] text-muted-foreground">
                      Awaiting live WhatsApp Business credentials (set WHATSAPP_ACCESS_TOKEN / PHONE_NUMBER_ID / VERIFY_TOKEN / APP_SECRET). The webhook, signature verification, and message pipeline are implemented and locally tested.
                    </p>
                  )}
                </div>
              ) : (
                <Empty />
              )}
            </Section>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------- helpers ----------------
const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);
const num = (v: number | null | undefined) => (typeof v === "number" ? v : 0);
const fmt = (v: number | null | undefined) => (v == null ? "—" : typeof v === "number" ? String(v) : v);

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border bg-card/50 p-4 backdrop-blur">
      <h2 className="mb-3 text-sm font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function Stat({ label, value, suffix, small }: { label: string; value: number | null | undefined; suffix?: string; small?: boolean }) {
  return (
    <div className={cn("rounded-xl border bg-background/60 p-3", small && "p-2")}>
      <div className={cn("font-semibold tabular-nums", small ? "text-lg" : "text-2xl")}>
        {fmt(value)}
        {value != null && suffix ? <span className="text-sm font-normal text-muted-foreground">{suffix}</span> : null}
      </div>
      <div className="mt-0.5 text-[11px] text-muted-foreground">{label}</div>
    </div>
  );
}

function BarList({ items }: { items: { label: string; value: number }[] }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <div className="flex-1 space-y-1.5">
      {items.map((i) => (
        <div key={i.label} className="flex items-center gap-2 text-xs">
          <span className="w-28 shrink-0 truncate text-muted-foreground">{i.label}</span>
          <span className="h-4 flex-1 overflow-hidden rounded bg-muted">
            <span className="block h-full rounded bg-primary/70" style={{ width: `${(i.value / max) * 100}%` }} />
          </span>
          <span className="w-8 shrink-0 text-right font-medium tabular-nums">{i.value}</span>
        </div>
      ))}
    </div>
  );
}

function Donut({ segments }: { segments: { label: string; value: number; color: string }[] }) {
  const total = Math.max(1, sum(segments.map((s) => s.value)));
  const R = 34;
  const C = 2 * Math.PI * R;
  let offset = 0;
  return (
    <svg viewBox="0 0 90 90" className="size-24 shrink-0 -rotate-90">
      <circle cx="45" cy="45" r={R} fill="none" stroke="hsl(var(--muted))" strokeWidth="12" />
      {segments.map((s) => {
        const len = (s.value / total) * C;
        const el = (
          <circle
            key={s.label}
            cx="45"
            cy="45"
            r={R}
            fill="none"
            stroke={s.color}
            strokeWidth="12"
            strokeDasharray={`${len} ${C - len}`}
            strokeDashoffset={-offset}
          />
        );
        offset += len;
        return el;
      })}
    </svg>
  );
}

/** Loading placeholder mirroring the real dashboard layout — no spinner flash, no content jump. */
function DashboardSkeleton() {
  return (
    <div className="animate-fade-in space-y-6" aria-hidden aria-busy="true">
      <div>
        <Skeleton className="mb-3 h-4 w-24" />
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {Array.from({ length: 7 }).map((_, i) => (
            <div key={i} className="rounded-xl border p-4">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="mt-3 h-7 w-16" />
            </div>
          ))}
        </div>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {Array.from({ length: 2 }).map((_, i) => (
          <div key={i} className="rounded-2xl border p-4">
            <Skeleton className="mb-4 h-4 w-28" />
            <Skeleton className="h-28 w-full rounded-xl" />
          </div>
        ))}
      </div>
    </div>
  );
}

function Table({ title, rows, empty }: { title: string; rows: string[][]; empty: string }) {
  return (
    <div className="rounded-xl border bg-background/60 p-3">
      <div className="mb-2 text-xs font-semibold">{title}</div>
      {rows.length === 0 ? (
        <p className="text-xs text-muted-foreground">{empty}</p>
      ) : (
        <table className="w-full text-xs">
          <tbody>
            {rows.map((r, i) => (
              <tr key={i} className="border-t first:border-t-0">
                <td className="max-w-0 truncate py-1.5 pr-2" title={r[0]}>{r[0]}</td>
                <td className="py-1.5 text-right font-medium tabular-nums">{r[1]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function Empty({ note }: { note?: string }) {
  return (
    <div className="rounded-xl border border-dashed bg-muted/20 p-4 text-center">
      <p className="text-sm font-medium text-muted-foreground">No data available yet.</p>
      {note && <p className="mx-auto mt-1 max-w-md text-[11px] text-muted-foreground/80">{note}</p>}
    </div>
  );
}

function HealthPill({ label, status }: { label: string; status: string }) {
  const ok = status === "ok";
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium", ok ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300" : "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300")}>
      <span className={cn("size-2 rounded-full", ok ? "bg-emerald-500" : "bg-amber-500")} />
      {label}
    </span>
  );
}
