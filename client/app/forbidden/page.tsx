import Link from "next/link";
import { Button } from "@/components/ui";
export default function Forbidden() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-3xl font-semibold">403 — Forbidden</p>
      <p className="text-muted-foreground">You do not have permission to view this page.</p>
      <Button asChild><Link href="/chat">Back to chat</Link></Button>
    </div>
  );
}
