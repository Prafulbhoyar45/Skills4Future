import { CitationCard } from "@/features/chat/CitationCard";
import { EmptyState } from "@/components/ui";
import { FileSearch } from "lucide-react";
import type { Citation } from "@/types/api";

export function SourcePanel({ citations }: { citations: Citation[] }) {
  return (
    <aside aria-label="Sources" className="w-full space-y-2">
      <h2 className="text-sm font-semibold">Sources</h2>
      {citations.length === 0 ? (
        <EmptyState icon={FileSearch} title="No sources" description="Sources appear here when an answer is grounded." />
      ) : (
        citations.map((c, i) => <CitationCard key={c.chunk_id} citation={c} index={i} />)
      )}
    </aside>
  );
}
