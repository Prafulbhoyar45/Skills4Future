"use client";

import { motion, useReducedMotion } from "framer-motion";
import { ArrowLeft, ArrowUpRight, Database, MessagesSquare, Quote, Sparkles } from "lucide-react";
import * as React from "react";
import { BrandMark } from "@/components/shared/Brand";
import { DocumentWorkspace } from "@/features/chat/DocumentWorkspace";
import {
  FEATURES,
  STARTER_CHIPS,
  STARTER_SECTIONS,
  type Feature,
  type StarterCard,
} from "@/features/chat/features";
import { cn } from "@/lib/utils";
import { useChatStore, useUiStore, type ChatLanguage } from "@/store";

const LANGS: { code: ChatLanguage; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "gu", label: "ગુજરાતી" },
];

/**
 * Minimal, premium homepage. The composer is the primary focus; a small row of feature cards is
 * secondary. Every card opens a REAL capability — Chat, Ask-PDF, Voice, Multilingual. No prompt-
 * workflow, no "Soon", no unimplemented Analytics/WhatsApp/LMS.
 */
export function WelcomeScreen({ onPick }: { onPick: (prompt: string) => void }) {
  const reduce = useReducedMotion();
  const chats = useChatStore((s) => s.chats);
  const language = useUiStore((s) => s.language);
  const setLanguage = useUiStore((s) => s.setLanguage);
  const requestVoice = useUiStore((s) => s.requestVoice);
  const [docOpen, setDocOpen] = React.useState(false);
  const [mode, setMode] = React.useState<"hub" | "quickstart">("hub");

  const conversations = chats.length;
  const answers = chats.reduce(
    (n, c) => n + (c.messages?.filter((m) => m.role === "assistant").length ?? 0),
    0,
  );

  const activate = (f: Feature) => {
    switch (f.action) {
      case "workspace":
        setDocOpen(true);
        break;
      case "voice":
        requestVoice();
        break;
      case "language": {
        const el = document.getElementById("lang-switch");
        el?.scrollIntoView({ behavior: "smooth", block: "center" });
        el?.querySelector<HTMLButtonElement>("button")?.focus();
        break;
      }
      case "chat":
      default:
        // Open the official Skills4Future Quick-Start cards (grounded starter prompts).
        setMode("quickstart");
    }
  };

  const rise = (i: number) =>
    reduce
      ? {}
      : {
          initial: { opacity: 0, y: 12 },
          animate: { opacity: 1, y: 0 },
          transition: { delay: 0.05 * i, duration: 0.34, ease: [0.22, 1, 0.36, 1] as const },
        };

  return (
    <div className="relative mx-auto w-full max-w-3xl px-4 py-10 sm:py-16">
      {/* Decorative, animated hero backdrop — aurora + floating blobs. Clipped so nothing
          overflows the viewport; frozen for prefers-reduced-motion via the global media query. */}
      <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
        <div className="s4f-aurora absolute inset-0" />
        <span className="s4f-blob left-[-3rem] top-8 size-56 bg-[hsl(var(--brand-green)/0.3)]" />
        <span
          className="s4f-blob right-[-2.5rem] top-24 size-52 bg-[hsl(var(--brand-blue)/0.26)]"
          style={{ animationDelay: "-7s" }}
        />
      </div>
      <motion.header {...rise(0)} className="flex flex-col items-center text-center">
        <div className="relative">
          <div aria-hidden className="absolute -inset-8 -z-10 rounded-full bg-[hsl(var(--brand-green)/0.16)] blur-3xl" />
          <BrandMark size={56} />
        </div>
        <h1 className="mt-7 text-3xl font-semibold tracking-tight sm:text-5xl">
          Welcome back <span className="inline-block">👋</span>
        </h1>
        <p className="mx-auto mt-4 max-w-lg text-base leading-relaxed text-muted-foreground sm:text-lg">
          Your <span className="s4f-gradient-text font-semibold">Skills4Future AI</span> assistant —
          ask anything about the program, grounded in the official knowledge base with citations.
        </p>

        <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
          <StatPill icon={<Database className="size-3.5" />} label="Knowledge Base" value="grounded + cited" />
          {conversations > 0 ? (
            <StatPill icon={<MessagesSquare className="size-3.5" />} label="Conversations" value={String(conversations)} />
          ) : null}
          {answers > 0 ? (
            <StatPill icon={<Sparkles className="size-3.5" />} label="Answers" value={String(answers)} />
          ) : null}
        </div>

        <div id="lang-switch" className="mt-5 inline-flex items-center gap-1 rounded-full border bg-card/70 p-1 backdrop-blur">
          {LANGS.map((l) => (
            <button
              key={l.code}
              type="button"
              onClick={() => setLanguage(l.code)}
              aria-pressed={language === l.code}
              className={cn(
                "relative rounded-full px-3 py-1 text-xs font-medium transition-colors",
                language === l.code ? "text-primary-foreground" : "text-muted-foreground hover:text-foreground",
              )}
            >
              {language === l.code && (
                <motion.span
                  layoutId="lang-active"
                  className="absolute inset-0 -z-10 rounded-full bg-primary"
                  transition={{ type: "spring", stiffness: 400, damping: 32 }}
                />
              )}
              {l.label}
            </button>
          ))}
        </div>
      </motion.header>

      {mode === "hub" ? (
        <>
          <motion.div {...rise(1)} className="mt-9 flex flex-wrap items-center justify-center gap-2.5">
            {STARTER_CHIPS.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => onPick(c)}
                className="group inline-flex items-center gap-1.5 rounded-full border bg-card/70 px-3.5 py-2 text-[13px] font-medium text-foreground/80 backdrop-blur transition-all duration-200 hover:-translate-y-0.5 hover:border-primary/40 hover:text-brand-green-strong hover:shadow-[0_6px_18px_-8px_hsl(var(--brand-green)/0.4)]"
              >
                <Quote className="size-3 opacity-40 transition-opacity group-hover:opacity-100" />
                {c}
              </button>
            ))}
          </motion.div>

          <div className="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {FEATURES.map((f, i) => (
              <FeatureCard key={f.id} feature={f} onActivate={activate} anim={rise(2 + i)} />
            ))}
          </div>
        </>
      ) : (
        <div className="mt-8">
          <div className="mb-4 flex items-center justify-between px-1">
            <button
              onClick={() => setMode("hub")}
              className="inline-flex items-center gap-1 rounded-full border bg-card/60 px-2.5 py-1 text-xs font-medium text-muted-foreground backdrop-blur transition-colors hover:text-foreground"
            >
              <ArrowLeft className="size-3.5" /> All features
            </button>
            <span className="text-xs font-medium text-muted-foreground">Quick start</span>
          </div>
          <div className="space-y-5">
            {STARTER_SECTIONS.map((section, si) => (
              <section key={section.key} aria-label={section.label}>
                <h3 className="mb-2 flex items-center gap-2 px-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  {section.label}
                  <span className="h-px flex-1 bg-gradient-to-r from-border to-transparent" />
                </h3>
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
                  {section.cards.map((c, i) => (
                    <QuickStartCard key={c.title} card={c} onPick={onPick} anim={rise(1 + si + i * 0.12)} />
                  ))}
                </div>
              </section>
            ))}
          </div>
        </div>
      )}

      <DocumentWorkspace open={docOpen} onClose={() => setDocOpen(false)} />
    </div>
  );
}

function StatPill({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border bg-card/60 px-3 py-1 text-xs backdrop-blur">
      <span className="text-primary">{icon}</span>
      <span className="text-muted-foreground">{label}</span>
      <span className="font-semibold">{value}</span>
    </span>
  );
}

function QuickStartCard({
  card,
  onPick,
  anim,
}: {
  card: StarterCard;
  onPick: (prompt: string) => void;
  anim: object;
}) {
  const Icon = card.icon;
  return (
    <motion.button
      {...anim}
      type="button"
      onClick={() => onPick(card.prompt)}
      whileHover={{ y: -2 }}
      title={card.prompt}
      className="group flex items-center gap-2.5 rounded-xl border bg-card/60 p-3 text-left backdrop-blur-xl transition-all hover:border-primary/40 hover:shadow-[0_6px_20px_-10px_hsl(var(--brand-green)/0.35)] focus-visible:border-primary/50 focus-visible:outline-none"
    >
      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-[hsl(var(--brand-green)/0.18)] to-[hsl(var(--brand-blue)/0.14)] text-brand-green-strong">
        <Icon className="size-4" />
      </span>
      <span className="min-w-0 text-xs font-medium leading-snug">{card.title}</span>
    </motion.button>
  );
}

function FeatureCard({
  feature,
  onActivate,
  anim,
}: {
  feature: Feature;
  onActivate: (feature: Feature) => void;
  anim: object;
}) {
  const Icon = feature.icon;
  return (
    <motion.button
      {...anim}
      type="button"
      onClick={() => onActivate(feature)}
      whileHover={{ y: -3 }}
      className="group relative flex flex-col overflow-hidden rounded-2xl border bg-card/60 p-4 text-left backdrop-blur-xl transition-all hover:border-primary/40 hover:shadow-[0_8px_30px_-12px_hsl(var(--brand-green)/0.35)] focus-visible:border-primary/50"
    >
      <span
        aria-hidden
        className="pointer-events-none absolute inset-0 -z-10 bg-gradient-to-br from-[hsl(var(--brand-green)/0.08)] to-[hsl(var(--brand-blue)/0.06)] opacity-0 transition-opacity group-hover:opacity-100"
      />
      <div className="flex items-center justify-between">
        <span className="flex size-10 items-center justify-center rounded-xl bg-gradient-to-br from-[hsl(var(--brand-green)/0.18)] to-[hsl(var(--brand-blue)/0.14)] text-brand-green-strong">
          <Icon className="size-5" />
        </span>
        <ArrowUpRight className="size-4 text-muted-foreground opacity-0 transition group-hover:opacity-100" />
      </div>
      <h3 className="mt-3 text-sm font-semibold leading-snug">{feature.title}</h3>
      <p className="mt-1 text-xs text-muted-foreground">{feature.desc}</p>
    </motion.button>
  );
}
