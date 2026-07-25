"use client";

import { motion } from "framer-motion";
import {
  ArrowRight,
  BadgeCheck,
  BookOpen,
  GraduationCap,
  HelpCircle,
  Languages,
  LifeBuoy,
} from "lucide-react";
import Link from "next/link";
import { BrandLockup, BrandMark } from "@/components/shared/Brand";
import { Button } from "@/components/ui";

const FEATURES = [
  { icon: LifeBuoy, title: "Program Support", desc: "Guidance across every Skills4Future program." },
  { icon: GraduationCap, title: "Admissions", desc: "Eligibility, registration and enrollment help." },
  { icon: BookOpen, title: "Courses", desc: "Curriculum, modules and learning outcomes." },
  { icon: BadgeCheck, title: "Certifications", desc: "Assessments, criteria and certificates." },
  { icon: HelpCircle, title: "FAQs", desc: "Instant answers to the most common questions." },
  { icon: Languages, title: "Multilingual", desc: "English, Hindi and Gujarati — you choose." },
];

export default function Landing() {
  return (
    <div className="relative flex min-h-dvh flex-col overflow-hidden px-safe">
      <div className="s4f-hero-glow pointer-events-none absolute inset-0" aria-hidden />
      <div className="s4f-surface-grid pointer-events-none absolute inset-0 opacity-60" aria-hidden />

      <header className="relative z-10 flex items-center justify-between px-6 pt-safe-2 pb-3">
        <BrandLockup />
        <Button asChild variant="ghost" className="h-11 rounded-xl px-4">
          <Link href="/chat">Sign in</Link>
        </Button>
      </header>

      <main className="relative z-10 flex flex-1 flex-col items-center justify-center px-6 py-10 text-center">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="inline-flex items-center gap-2 rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground shadow-sm"
        >
          <span className="flex size-1.5 rounded-full bg-success" />
          Skills4Future · Green Skills &amp; AI · Challenge 2026
        </motion.div>

        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.05, duration: 0.4 }}
          className="mt-8"
        >
          <BrandMark size={64} className="mx-auto" />
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          className="mt-6 max-w-3xl text-balance text-4xl font-semibold tracking-tight sm:text-6xl"
        >
          <span className="s4f-gradient-text">Skills4Future</span> AI Assistant
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.16, duration: 0.5 }}
          className="mt-5 max-w-xl text-pretty text-base text-muted-foreground sm:text-lg"
        >
          Your AI-powered Trainer Companion for Skills4Future Programs — grounded answers with
          citations you can trust.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.22, duration: 0.5 }}
          className="mt-8 flex flex-wrap items-center justify-center gap-3"
        >
          <Button asChild size="lg" className="group h-12 rounded-2xl px-7 text-base shadow-md">
            <Link href="/chat">
              Start Chatting
              <ArrowRight className="size-5 transition-transform group-hover:translate-x-0.5" />
            </Link>
          </Button>
          <Button asChild variant="outline" size="lg" className="h-12 rounded-2xl px-7 text-base">
            <Link href="#features">Learn More</Link>
          </Button>
        </motion.div>

        <motion.div
          id="features"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.5 }}
          className="mt-16 grid w-full max-w-5xl grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
        >
          {FEATURES.map((f) => (
            <div key={f.title} className="rounded-2xl border bg-card/80 p-5 text-left shadow-sm backdrop-blur">
              <span className="inline-flex size-10 items-center justify-center rounded-xl bg-primary/12 text-brand-green-strong">
                <f.icon className="size-5" />
              </span>
              <h3 className="mt-3 text-sm font-semibold">{f.title}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{f.desc}</p>
            </div>
          ))}
        </motion.div>
      </main>

      <footer className="relative z-10 px-6 pb-safe-4 pt-6 text-center text-xs text-muted-foreground">
        Skills4Future · Edunet Foundation × Shell — Green Skills &amp; AI
      </footer>
    </div>
  );
}
