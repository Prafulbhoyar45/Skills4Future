"use client";
import { Database, LogOut, Menu, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import {
  Avatar, AvatarFallback, Button, DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui";
import { BrandLockup } from "@/components/shared/Brand";
import { ThemeToggle } from "@/components/shared/ThemeToggle";
import { useAuth } from "@/hooks";
import { useUiStore } from "@/store";

function StatusPill({ icon: Icon, label, value }: { icon: typeof Database; label: string; value: string }) {
  return (
    <div className="hidden items-center gap-1.5 rounded-full border bg-card/70 px-3 py-1.5 text-xs backdrop-blur transition-colors hover:border-border/80 lg:inline-flex">
      <Icon className="size-3.5 text-muted-foreground" aria-hidden />
      <span className="text-muted-foreground">{label}</span>
      <span className="flex items-center gap-1.5 font-medium">
        <span className="relative flex size-1.5">
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-success/50" />
          <span className="relative inline-flex size-1.5 rounded-full bg-success" />
        </span>
        {value}
      </span>
    </div>
  );
}

export function Header() {
  const router = useRouter();
  const { user, clear } = useAuth();
  const toggleSidebar = useUiStore((s) => s.toggleSidebar);
  const logout = () => { clear(); router.replace("/login"); };
  const email = user?.subject ?? "Guest";
  const initials = email.slice(0, 2).toUpperCase();

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-2 border-b bg-card/70 px-3 pt-safe backdrop-blur-xl">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" onClick={toggleSidebar} aria-label="Toggle sidebar">
          <Menu className="size-4" />
        </Button>
        <div className="md:hidden">
          <BrandLockup markSize={28} />
        </div>
      </div>

      <div className="flex items-center gap-2">
        <StatusPill icon={Database} label="Knowledge Base" value="Active" />
        <StatusPill icon={Sparkles} label="Gemini" value="Online" />
        <ThemeToggle />
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label="Account menu">
              <Avatar className="size-8">
                <AvatarFallback className="bg-primary/15 text-xs font-semibold text-brand-green-strong">{initials}</AvatarFallback>
              </Avatar>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="flex flex-col">
              <span className="truncate text-sm">{email}</span>
              <span className="text-xs font-normal text-muted-foreground">Skills4Future Trainer</span>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={logout}><LogOut className="size-4" /> Sign out</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
