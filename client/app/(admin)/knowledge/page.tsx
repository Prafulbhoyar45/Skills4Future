import { AppShell, ProtectedRoute } from "@/components/layout";
import { KnowledgeDashboard } from "@/features/knowledge";

export default function KnowledgePage() {
  return (
    <ProtectedRoute requireRole="administrator">
      <AppShell><KnowledgeDashboard /></AppShell>
    </ProtectedRoute>
  );
}
