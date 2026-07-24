"use client";

import { motion } from "framer-motion";
import { ArrowUpRight } from "lucide-react";
import { BrandMark } from "@/components/shared/Brand";
import { CAPABILITIES } from "@/features/chat/prompts";

/** Empty-state welcome: branded greeting + the 10 clickable capability cards. */
export function WelcomeScreen({ onPick }: { onPick: (prompt: string) => void }) {
  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10">
      <div className="text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
        >
          <BrandMark size={56} className="mx-auto" />
        </motion.div>
        <motion.h1
          className="mt-6 text-2xl font-semibold tracking-tight sm:text-3xl"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.06, duration: 0.4 }}
        >
          Hello! I&apos;m your <span className="s4f-gradient-text">Skills4Future AI Assistant</span>.
        </motion.h1>
        <motion.p
          className="mx-auto mt-2 max-w-xl text-sm text-muted-foreground"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.12, duration: 0.4 }}
        >
          Ask me anything about the Skills4Future program — grounded in the official knowledge base,
          with citations and a confidence score. Pick a topic to get started.
        </motion.p>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {CAPABILITIES.map((c, i) => (
          <motion.button
            key={c.title}
            type="button"
            onClick={() => onPick(c.prompt)}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.16 + i * 0.03, duration: 0.32 }}
            className="group flex flex-col rounded-2xl border bg-card p-4 text-left shadow-sm transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md focus-visible:border-primary/40"
          >
            <div className="flex items-center justify-between">
              <span className="flex size-9 items-center justify-center rounded-xl bg-primary/12 text-brand-green-strong">
                <c.icon className="size-[18px]" />
              </span>
              <ArrowUpRight className="size-4 text-muted-foreground opacity-0 transition group-hover:opacity-100" />
            </div>
            <h3 className="mt-3 text-sm font-semibold leading-snug">{c.title}</h3>
            <p className="mt-1 line-clamp-1 text-xs text-muted-foreground">{c.examples[0]}</p>
          </motion.button>
        ))}
      </div>
    </div>
  );
}
