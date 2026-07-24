"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { BookText, Loader2, Lock, Mail, ShieldCheck, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button, Input, Label, Separator } from "@/components/ui";
import { BrandLockup, BrandMark } from "@/components/shared/Brand";
import { useAuth, useToast } from "@/hooks";
import { authService } from "@/services/authService";
import type { SessionUser } from "@/store";

const schema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});
type Values = z.infer<typeof schema>;

const IS_DEV = process.env.NODE_ENV === "development";

function decode(token: string): SessionUser | null {
  try {
    const p = JSON.parse(atob(token.split(".")[1] ?? "")) as { sub?: string; roles?: string[] };
    return p.sub ? { subject: p.sub, roles: (p.roles ?? []) as SessionUser["roles"] } : null;
  } catch {
    return null;
  }
}

export function LoginForm() {
  const router = useRouter();
  const { setSession } = useAuth();
  const { toast } = useToast();
  const [devToken, setDevToken] = React.useState("");

  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  const onSubmit = async (values: Values) => {
    try {
      const { access_token } = await authService.login(values.email, values.password);
      const user = decode(access_token);
      if (!user) throw new Error("invalid token");
      setSession(access_token, user);
      router.replace("/chat");
    } catch {
      toast({ title: "Sign-in failed", description: "Invalid email or password. Check your credentials and try again.", variant: "destructive" });
    }
  };

  const useDevToken = () => {
    const user = decode(devToken.trim());
    if (!user) { toast({ title: "Invalid token", variant: "destructive" }); return; }
    setSession(devToken.trim(), user);
    router.replace("/chat");
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Brand panel */}
      <div className="s4f-brand-gradient relative hidden flex-col justify-between overflow-hidden p-10 text-white lg:flex">
        <div className="s4f-surface-grid absolute inset-0 opacity-20" aria-hidden />
        <div className="relative flex items-center gap-2.5">
          <BrandMark size={36} className="bg-white/15 ring-white/30" />
          <span className="text-lg font-semibold tracking-tight">Skills4Future</span>
        </div>
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="relative max-w-md"
        >
          <h1 className="text-3xl font-semibold leading-tight tracking-tight">
            The AI assistant for Skills4Future trainers.
          </h1>
          <p className="mt-3 text-white/80">
            Grounded answers about programs, admissions, curriculum, internships and capstone projects —
            with citations you can trust.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-white/90">
            <li className="flex items-center gap-3"><Sparkles className="size-4" /> Instant, grounded responses</li>
            <li className="flex items-center gap-3"><BookText className="size-4" /> Verifiable source citations</li>
            <li className="flex items-center gap-3"><ShieldCheck className="size-4" /> Never guesses — abstains when unsure</li>
          </ul>
        </motion.div>
        <p className="relative text-xs text-white/60">Edunet Foundation × Shell · Green Skills &amp; AI</p>
      </div>

      {/* Form panel */}
      <div className="flex items-center justify-center p-6">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="w-full max-w-sm"
        >
          <div className="mb-8 lg:hidden">
            <BrandLockup markSize={36} />
          </div>
          <h2 className="text-2xl font-semibold tracking-tight">Welcome back</h2>
          <p className="mt-1 text-sm text-muted-foreground">Sign in to your Skills4Future assistant.</p>

          <form className="mt-6 space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
            <div className="space-y-1.5">
              <Label htmlFor="email">Email</Label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input id="email" type="email" autoComplete="username" placeholder="you@skills4future.local" className="pl-9" {...form.register("email")} />
              </div>
              {form.formState.errors.email ? <p className="text-xs text-destructive">{form.formState.errors.email.message}</p> : null}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input id="password" type="password" autoComplete="current-password" placeholder="••••••••" className="pl-9" {...form.register("password")} />
              </div>
              {form.formState.errors.password ? <p className="text-xs text-destructive">{form.formState.errors.password.message}</p> : null}
            </div>
            <Button type="submit" className="h-11 w-full rounded-xl text-base" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? <Loader2 className="size-4 animate-spin" /> : null}
              Sign in
            </Button>
          </form>

          {IS_DEV ? (
            <div className="mt-8">
              <div className="flex items-center gap-3">
                <Separator className="flex-1" />
                <span className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Developer Login</span>
                <Separator className="flex-1" />
              </div>
              <div className="mt-3 space-y-2">
                <Input id="devtoken" placeholder="Paste a signed JWT" value={devToken} onChange={(e) => setDevToken(e.target.value)} />
                <Button type="button" variant="outline" className="w-full" onClick={useDevToken} disabled={!devToken.trim()}>
                  Use token
                </Button>
                <p className="text-center text-[11px] text-muted-foreground">Visible in development only.</p>
              </div>
            </div>
          ) : null}
        </motion.div>
      </div>
    </div>
  );
}
