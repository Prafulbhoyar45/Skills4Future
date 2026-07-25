"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { BookText, Eye, EyeOff, Lock, Mail, ShieldCheck, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button, Input, Label } from "@/components/ui";
import { BrandLockup, BrandMark } from "@/components/shared/Brand";
import { useAuth, useToast } from "@/hooks";
import { authService } from "@/services/authService";
import type { SessionUser } from "@/store";

const schema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});
type Values = z.infer<typeof schema>;

function decode(token: string): SessionUser | null {
  try {
    const p = JSON.parse(atob(token.split(".")[1] ?? "")) as { sub?: string; roles?: string[] };
    return p.sub ? { subject: p.sub, roles: (p.roles ?? []) as SessionUser["roles"] } : null;
  } catch {
    return null;
  }
}

const HIGHLIGHTS = [
  { icon: Sparkles, text: "Instant, grounded responses" },
  { icon: BookText, text: "Verifiable source citations" },
  { icon: ShieldCheck, text: "Never guesses — abstains when unsure" },
];

/** Animated inline field error — slides/fades in so validation feels responsive, not jarring. */
function FieldError({ message }: { message?: string }) {
  return (
    <AnimatePresence initial={false}>
      {message ? (
        <motion.p
          initial={{ opacity: 0, height: 0, y: -4 }}
          animate={{ opacity: 1, height: "auto", y: 0 }}
          exit={{ opacity: 0, height: 0, y: -4 }}
          transition={{ duration: 0.18 }}
          className="pt-1 text-xs font-medium text-destructive"
          role="alert"
        >
          {message}
        </motion.p>
      ) : null}
    </AnimatePresence>
  );
}

export function LoginForm() {
  const router = useRouter();
  const { setSession } = useAuth();
  const { toast } = useToast();
  const [showPassword, setShowPassword] = React.useState(false);

  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "" },
    mode: "onTouched",
  });

  const onSubmit = async (values: Values) => {
    try {
      const { access_token } = await authService.login(values.email, values.password);
      const user = decode(access_token);
      if (!user) throw new Error("invalid token");
      setSession(access_token, user);
      router.replace("/chat");
    } catch {
      toast({
        title: "Sign-in failed",
        description: "Invalid email or password. Check your credentials and try again.",
        variant: "destructive",
      });
    }
  };

  const submitting = form.formState.isSubmitting;

  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.1fr_1fr]">
      {/* ── Brand panel (desktop) — deep gradient, aurora, floating light, product proof ── */}
      <div className="relative hidden overflow-hidden bg-[hsl(150_28%_9%)] lg:block">
        <div className="s4f-aurora absolute inset-0 opacity-90" aria-hidden />
        <div className="s4f-surface-grid absolute inset-0 opacity-[0.15]" aria-hidden />
        <span
          aria-hidden
          className="s4f-blob left-[-4rem] top-[-3rem] size-72 bg-[hsl(var(--brand-green)/0.5)]"
        />
        <span
          aria-hidden
          className="s4f-blob bottom-[-4rem] right-[-3rem] size-72 bg-[hsl(var(--brand-blue)/0.4)]"
          style={{ animationDelay: "-8s" }}
        />

        <div className="relative flex h-full flex-col justify-between p-12 text-white">
          <div className="flex items-center gap-2.5">
            <BrandMark size={38} className="bg-white/15 ring-white/25" />
            <span className="text-lg font-semibold tracking-tight">Skills4Future</span>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="max-w-md"
          >
            <span className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium text-white/80 backdrop-blur">
              <Sparkles className="size-3.5" /> Edunet Foundation × Shell
            </span>
            <h1 className="mt-6 text-4xl font-semibold leading-[1.1] tracking-tight">
              The AI assistant for Skills4Future trainers.
            </h1>
            <p className="mt-4 text-base leading-relaxed text-white/70">
              Grounded answers about programs, admissions, curriculum, internships and capstone
              projects — every response backed by citations you can trust.
            </p>

            <ul className="mt-9 space-y-3.5">
              {HIGHLIGHTS.map(({ icon: Icon, text }, i) => (
                <motion.li
                  key={text}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.25 + i * 0.1, duration: 0.4 }}
                  className="flex items-center gap-3 text-sm text-white/90"
                >
                  <span className="flex size-7 items-center justify-center rounded-lg bg-white/10 ring-1 ring-inset ring-white/15">
                    <Icon className="size-4" />
                  </span>
                  {text}
                </motion.li>
              ))}
            </ul>
          </motion.div>

          <p className="text-xs text-white/45">Green Skills &amp; AI · Trainer Enablement Platform</p>
        </div>
      </div>

      {/* ── Form panel — floating card on a soft, textured light surface ── */}
      <div className="relative flex items-center justify-center overflow-hidden px-6 py-10">
        <div className="s4f-hero-glow absolute inset-0" aria-hidden />
        <div className="s4f-surface-grid absolute inset-0 opacity-40 lg:hidden" aria-hidden />

        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          className="relative w-full max-w-[400px]"
        >
          <div className="mb-8 flex justify-center lg:hidden">
            <BrandLockup markSize={38} />
          </div>

          <div className="rounded-3xl border bg-card/80 p-8 backdrop-blur-xl s4f-elevate-lg sm:p-9">
            <div className="text-center">
              <h2 className="text-[1.6rem] font-semibold tracking-tight">Welcome back</h2>
              <p className="mt-1.5 text-sm text-muted-foreground">
                Sign in to your Skills4Future assistant.
              </p>
            </div>

            <form className="mt-7 space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
              <div>
                <Label htmlFor="email">Email</Label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    id="email"
                    type="email"
                    autoComplete="username"
                    placeholder="you@skills4future.local"
                    aria-invalid={!!form.formState.errors.email}
                    className="pl-10"
                    {...form.register("email")}
                  />
                </div>
                <FieldError message={form.formState.errors.email?.message} />
              </div>

              <div>
                <Label htmlFor="password">Password</Label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    placeholder="••••••••"
                    aria-invalid={!!form.formState.errors.password}
                    className="px-10"
                    {...form.register("password")}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    aria-pressed={showPassword}
                    className="absolute right-2.5 top-1/2 flex size-7 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                  </button>
                </div>
                <FieldError message={form.formState.errors.password?.message} />
              </div>

              <Button type="submit" size="lg" className="mt-2 w-full" loading={submitting}>
                {submitting ? "Signing in…" : "Sign in"}
              </Button>
            </form>
          </div>

          <p className="mt-6 text-center text-xs text-muted-foreground">
            Protected access · Your session is encrypted end-to-end.
          </p>
        </motion.div>
      </div>
    </div>
  );
}
