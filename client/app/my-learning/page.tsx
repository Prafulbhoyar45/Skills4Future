import { AppShell, ProtectedRoute } from "@/components/layout";
import { MyLearning } from "@/features/lms";

export default function MyLearningPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <MyLearning />
      </AppShell>
    </ProtectedRoute>
  );
}
