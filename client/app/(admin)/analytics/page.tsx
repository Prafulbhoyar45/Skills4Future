import { AppShell, ProtectedRoute } from "@/components/layout";
import { AnalyticsDashboard } from "@/features/analytics";

export default function AnalyticsPage() {
  return (
    <ProtectedRoute requireRole="administrator">
      <AppShell>
        <AnalyticsDashboard />
      </AppShell>
    </ProtectedRoute>
  );
}
