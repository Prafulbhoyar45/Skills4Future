"use client";
import { Button, Skeleton, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui";
import { StatusBadge } from "@/features/knowledge/StatusBadge";
import { useDocumentVersions, useTransitionVersion, useToast } from "@/hooks";
import type { ApprovalAction } from "@/types/api";

const ACTIONS: { action: ApprovalAction; label: string }[] = [
  { action: "submit_for_review", label: "Submit" },
  { action: "approve", label: "Approve" },
  { action: "reject", label: "Reject" },
  { action: "archive", label: "Archive" },
];

export function VersionHistory({ documentId }: { documentId: string }) {
  const { data, isLoading } = useDocumentVersions(documentId);
  const transition = useTransitionVersion(documentId);
  const { toast } = useToast();

  const run = (versionId: string, action: ApprovalAction) =>
    transition.mutate({ versionId, body: { action } }, {
      onSuccess: () => toast({ title: `Version ${action}`, variant: "success" }),
      onError: (e) => toast({ title: "Transition failed", description: String(e), variant: "destructive" }),
    });

  if (isLoading) return <Skeleton className="h-24" />;
  if (!data?.length) return <p className="text-sm text-muted-foreground">No versions.</p>;

  return (
    <Table>
      <TableHeader><TableRow><TableHead>Version</TableHead><TableHead>Status</TableHead><TableHead>Actions</TableHead></TableRow></TableHeader>
      <TableBody>
        {data.map((v) => (
          <TableRow key={v.id}>
            <TableCell className="font-mono text-xs">{v.id.slice(0, 8)}</TableCell>
            <TableCell><StatusBadge state={v.state} /></TableCell>
            <TableCell className="flex flex-wrap gap-1">
              {ACTIONS.map((a) => (
                <Button key={a.action} size="sm" variant="outline" disabled={transition.isPending}
                  onClick={() => run(v.id, a.action)}>{a.label}</Button>
              ))}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
