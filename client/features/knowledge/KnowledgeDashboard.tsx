import { DocumentLookup } from "@/features/knowledge/DocumentLookup";
import { KbVersions } from "@/features/knowledge/KbVersions";
import { UploadForm } from "@/features/knowledge/UploadForm";

/** Knowledge management dashboard. All operations call the backend knowledge APIs. */
export function KnowledgeDashboard() {
  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-semibold">Knowledge Management</h1>
        <p className="text-sm text-muted-foreground">Register, version, and approve knowledge base content.</p>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <UploadForm />
        <KbVersions />
      </div>
      <DocumentLookup />
    </div>
  );
}
