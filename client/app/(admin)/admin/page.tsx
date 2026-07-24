import { AppShell, ProtectedRoute } from "@/components/layout";
import { AdminDashboard } from "@/features/admin";

export default function AdminPage() {
  return (
    <ProtectedRoute requireRole="administrator">
      <AppShell><AdminDashboard /></AppShell>
    </ProtectedRoute>
  );
}
