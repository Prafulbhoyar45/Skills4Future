import Link from "next/link";
import { Button } from "@/components/ui";
export default function Unauthorized() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-3xl font-semibold">Session expired</p>
      <p className="text-muted-foreground">Please sign in again to continue.</p>
      <Button asChild><Link href="/login">Sign in</Link></Button>
    </div>
  );
}
