/**
 * Suggested follow-up prompts offered after an answer (rendered by `SuggestedFollowups`).
 *
 * All five are verified against the LIVE pipeline (2026-07-25 KB audit): each returns a grounded
 * (source=knowledge_base) answer with citations. No placeholder or future-topic prompts.
 *
 * Removed in the same audit: the unused `CAPABILITIES` card list, which was never rendered
 * (`WelcomeScreen` uses `features.ts`) and still advertised an unverified "How do I access the LMS?"
 * prompt. Dead, potentially-misleading code — deleted so the frontend never surfaces it.
 */
export const FOLLOWUP_PROMPTS: string[] = [
  "Who is eligible to enroll?",
  "What does the curriculum cover?",
  "How are students assessed?",
  "What internships are available?",
  "How do I contact support?",
];
