"use client";
import { Button, Card, CardContent, CardHeader, CardTitle, Skeleton, StatusIndicator, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui";
import { formatDate } from "@/lib/format";
import { useCreateKbVersion, useKbVersions, useToast } from "@/hooks";

export function KbVersions() {
  const { data, isLoading } = useKbVersions();
  const create = useCreateKbVersion();
  const { toast } = useToast();
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between">
        <CardTitle>Knowledge base versions</CardTitle>
        <Button size="sm" disabled={create.isPending}
          onClick={() => create.mutate(undefined, { onSuccess: () => toast({ title: "KB version created", variant: "success" }) })}>
          New version
        </Button>
      </CardHeader>
      <CardContent>
        {isLoading ? <Skeleton className="h-24" /> : (
          <Table>
            <TableHeader><TableRow><TableHead>#</TableHead><TableHead>Active</TableHead><TableHead>Created</TableHead></TableRow></TableHeader>
            <TableBody>
              {(data ?? []).map((v) => (
                <TableRow key={v.id}>
                  <TableCell>{v.version_number}</TableCell>
                  <TableCell><StatusIndicator status={v.is_active ? "up" : "unknown"} label={v.is_active ? "active" : "inactive"} /></TableCell>
                  <TableCell>{formatDate(v.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
