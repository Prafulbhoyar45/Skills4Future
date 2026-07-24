import type { LucideIcon } from "lucide-react";
import {
  BadgeCheck,
  BookOpen,
  BatteryCharging,
  CalendarClock,
  GraduationCap,
  HelpCircle,
  Leaf,
  LifeBuoy,
  Layers,
  Sparkles,
} from "lucide-react";

export interface Capability {
  icon: LucideIcon;
  title: string;
  prompt: string; // sent on click
  examples: string[];
}

/** The 10 Skills4Future capability areas shown on the welcome screen. */
export const CAPABILITIES: Capability[] = [
  {
    icon: Sparkles,
    title: "Program Overview",
    prompt: "What is Skills4Future?",
    examples: ["What is Skills4Future?", "Who runs the program?", "What is the Foundation Program?"],
  },
  {
    icon: BookOpen,
    title: "Course Details & Curriculum",
    prompt: "What courses are available and what is the curriculum?",
    examples: ["What courses are available?", "What is the curriculum?"],
  },
  {
    icon: Leaf,
    title: "AI for Sustainable Development",
    prompt: "Explain AI for Sustainable Development in the Skills4Future program.",
    examples: ["Explain AI for Sustainable Development."],
  },
  {
    icon: BatteryCharging,
    title: "EV Technology Fundamentals",
    prompt: "What is taught in EV Technology?",
    examples: ["What is taught in EV Technology?"],
  },
  {
    icon: GraduationCap,
    title: "Admission & Enrollment",
    prompt: "Who is eligible and how do I register for Skills4Future?",
    examples: ["Who is eligible?", "How do I register?"],
  },
  {
    icon: BadgeCheck,
    title: "Certifications & Assessments",
    prompt: "How are students assessed and certified?",
    examples: ["How are students assessed?"],
  },
  {
    icon: Layers,
    title: "Learning Management System",
    prompt: "How do I access the Learning Management System (LMS)?",
    examples: ["How do I access LMS?"],
  },
  {
    icon: CalendarClock,
    title: "Training Schedule",
    prompt: "When are classes conducted?",
    examples: ["When are classes conducted?"],
  },
  {
    icon: HelpCircle,
    title: "Frequently Asked Questions",
    prompt: "What are the most frequently asked questions about Skills4Future?",
    examples: ["Ask a common question."],
  },
  {
    icon: LifeBuoy,
    title: "Student & Trainer Support",
    prompt: "How can I contact support and get trainer guidance?",
    examples: ["Contact support.", "Trainer guidance."],
  },
];

/** Suggested follow-up prompts offered after an answer (helper prompts). */
export const FOLLOWUP_PROMPTS: string[] = [
  "Who is eligible to enroll?",
  "What does the curriculum cover?",
  "How are students assessed?",
  "When are classes conducted?",
  "How do I contact support?",
];
