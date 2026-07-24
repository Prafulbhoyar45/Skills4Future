"use client";
import * as React from "react";
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Skeleton } from "@/components/ui";
import { formatDate } from "@/lib/format";
import { useDocument } from "@/hooks";
import { VersionHistory } from "@/features/knowledge/VersionHistory";

export function DocumentLookup() {
  const [pending, setPending] = React.useState("");
  const [id, setId] = React.useState<string | null>(null);
  const { data, isLoading, isError } = useDocument(id ?? "");

  return (
    <Card>
      <CardHeader><CardTitle>Document lookup</CardTitle></CardHeader>
      <CardContent className="space-y-3">
        <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); setId(pending.trim() || null); }}>
          <label htmlFor="docid" className="sr-only">Document ID</label>
          <Input id="docid" placeholder="Document ID (UUID)" value={pending} onChange={(e) => setPending(e.target.value)} />
          <Button type="submit">Look up</Button>
        </form>
        {id && isLoading ? <Skeleton className="h-20" /> : null}
        {id && isError ? <p className="text-sm text-destructive">Document not found.</p> : null}
        {data ? (
          <div className="space-y-3">
            <div className="text-sm">
              <p className="font-medium">{data.title}</p>
              <p className="text-muted-foreground">Format {data.source_format} · {formatDate(data.created_at)}</p>
            </div>
            <VersionHistory documentId={data.id} />
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
