import { Badge } from "@/components/ui";

const MAP: Record<string, { variant: "secondary" | "warning" | "success" | "destructive" | "outline"; label: string }> = {
  draft: { variant: "secondary", label: "Draft" },
  pending_approval: { variant: "warning", label: "In review" },
  approved: { variant: "success", label: "Approved" },
  superseded: { variant: "outline", label: "Superseded" },
  expired: { variant: "destructive", label: "Archived" },
};

/** Lifecycle status badge — mirrors the frozen KB lifecycle states (EDD §6). */
export function StatusBadge({ state }: { state: string }) {
  const cfg = MAP[state] ?? { variant: "outline" as const, label: state };
  return <Badge variant={cfg.variant}>{cfg.label}</Badge>;
}
