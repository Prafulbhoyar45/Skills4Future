import type { LucideIcon } from "lucide-react";
import {
  BadgeCheck,
  BookOpen,
  Briefcase,
  Calendar,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HelpCircle,
  Languages,
  Leaf,
  LifeBuoy,
  MessagesSquare,
  Mic,
  Presentation,
  Zap,
} from "lucide-react";

/** What a homepage card does when clicked — all four map to a REAL, working capability. */
export type FeatureAction = "chat" | "workspace" | "voice" | "language";

export interface Feature {
  id: string;
  icon: LucideIcon;
  title: string;
  desc: string;
  action: FeatureAction;
}

/**
 * Homepage feature cards — ONLY genuinely-distinct, implemented capabilities.
 *
 * Removed (per product decision): the "AI study tools"/career cards that merely sent a crafted
 * prompt to General AI, and every "Soon" card. Analytics / WhatsApp / LMS are NOT implemented and
 * are therefore not shown. Every card below opens a real feature.
 */
export const FEATURES: Feature[] = [
  {
    id: "chat",
    icon: MessagesSquare,
    title: "Skills4Future Chat",
    desc: "Ask about the program — grounded answers from the knowledge base, with citations.",
    action: "chat",
  },
  {
    id: "askpdf",
    icon: FileText,
    title: "Ask a PDF",
    desc: "Upload a PDF/DOCX/TXT/MD/PPTX and ask grounded, cited questions about it.",
    action: "workspace",
  },
  {
    id: "voice",
    icon: Mic,
    title: "Voice Chat",
    desc: "Speak your question and have answers read aloud — English, Hindi, or Gujarati.",
    action: "voice",
  },
  {
    id: "multilingual",
    icon: Languages,
    title: "Multilingual",
    desc: "Get answers in English, हिन्दी, or ગુજરાતી — pick your language above.",
    action: "language",
  },
];

/**
 * KB-grounded quick-start questions shown under the greeting.
 *
 * Every chip is verified against the LIVE pipeline: it returns a grounded (source=knowledge_base)
 * answer with citations. Two earlier chips were REMOVED in the 2026-07-25 KB audit because they
 * consistently abstained with `unfaithful` (retrieval hit the KB but no faithful answer could be
 * grounded), while a control query proved the KB + provider were healthy at the same time:
 *   • "How long is the internship?"        → 0/5 grounded (duration fact not faithfully groundable)
 *   • "What does the AI/ML track teach?"    → 0/4 grounded (no distinct AI/ML "track" in the KB)
 * They are replaced by two questions verified in the same audit, so the row still shows five that
 * actually work today — no placeholders, no future topics.
 */
export const STARTER_CHIPS: string[] = [
  "Who is eligible to join?",
  "What internships are available?",
  "How do I get certified?",
  "How are students assessed?",
  "Who are the program partners?",
];

export interface StarterCard {
  icon: LucideIcon;
  title: string;
  prompt: string;
}

export interface StarterSection {
  key: string;
  label: string;
  cards: StarterCard[];
}

/**
 * Official Skills4Future Quick-Start cards — shown (grouped into sections) in the empty chat after
 * "Skills4Future Chat". Each sends a REAL prompt. All 12 were verified against KB v4 to return a
 * grounded (source=knowledge_base) answer with citations before shipping.
 */
export const STARTER_SECTIONS: StarterSection[] = [
  {
    key: "getting-started",
    label: "Getting Started",
    cards: [
      { icon: BookOpen, title: "About Skills4Future", prompt: "Tell me about Skills4Future." },
      { icon: GraduationCap, title: "Courses & Curriculum", prompt: "What courses are available?" },
      { icon: FileText, title: "Admission Process", prompt: "Explain the admission process." },
    ],
  },
  {
    key: "learning",
    label: "Learning",
    cards: [
      { icon: Briefcase, title: "Internship Program", prompt: "Explain the internship program." },
      { icon: BadgeCheck, title: "Certifications", prompt: "Tell me about certificates." },
      { icon: ClipboardCheck, title: "Assessments", prompt: "Explain assessments." },
      { icon: Calendar, title: "Training Schedule", prompt: "Show the training schedule." },
      { icon: Leaf, title: "AI for Sustainable Development", prompt: "Explain AI for Sustainable Development." },
      { icon: Zap, title: "EV Technology", prompt: "Tell me about EV Technology." },
    ],
  },
  {
    key: "support",
    label: "Support",
    cards: [
      { icon: HelpCircle, title: "Frequently Asked Questions", prompt: "Show frequently asked questions." },
      { icon: LifeBuoy, title: "Student Support", prompt: "What student support is available?" },
      { icon: Presentation, title: "Trainer Support", prompt: "What trainer support is available?" },
    ],
  },
];

/** Flattened list (all 12) — used where a non-grouped view is convenient. */
export const STARTER_CARDS: StarterCard[] = STARTER_SECTIONS.flatMap((s) => s.cards);
