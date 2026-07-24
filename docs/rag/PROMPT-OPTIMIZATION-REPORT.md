# Prompt Optimization Report

**Date:** 2026-07-22 · The existing grounding prompt was **improved, not replaced.** Versioned `system.grounding@1.0.0 → 1.1.0` (immutable PromptOps); config points to 1.1.0.

## What changed (system prompt)
The prior system prompt was one terse sentence group. The optimized prompt keeps the same contract and
strengthens four areas exactly as scoped:

**Grounding (stricter, explicit):**
- Answer ONLY from the delimited `<<<CONTEXT>>>…<<<END CONTEXT>>>` block; treat it as the single source of truth.
- Never use outside/prior knowledge; if context and model knowledge disagree, use ONLY the context.
- If the answer isn't in context, reply with the exact canonical phrase (enables clean abstention detection).

**Citations:**
- Every claim must rest on the context; reference passages inline as `[source N]` using the numbered
  markers already present in the assembled context; cite only sources actually used.

**Multilingual response:**
- Detect the user's language **and script** and respond in it — English, Hindi (Devanagari), Gujarati,
  or **romanized** Hindi/Gujarati (mirror the script exactly).
- Translate grounded facts into the user's language but keep proper nouns, program names ("Skills4Future"),
  and URLs verbatim; **do not translate citations**.

**Abstention wording:**
- Canonical, friendly refusal used both in the prompt and in the code-level abstention message
  (`policy.py`): *"I don't have that information in the approved Skills4Future knowledge base. I can only
  answer questions covered by the official Skills4Future materials — please try rephrasing, or ask
  about programs, admissions, curriculum, internships, capstone projects, schedules, or FAQs."*

**Style:** concise, helpful, Markdown (short paragraphs, bullets, tables) — pairs with the frontend's Markdown renderer.

## Why these help (grounded-or-abstain preserved)
- The explicit "use ONLY context; if context disagrees with your knowledge, use context" line directly
  targets the *"if Gemini knows something the KB does not, do not use it"* requirement (Step 7).
- The exact-phrase abstention makes the model's refusal **machine-detectable**, so out-of-scope questions
  surface as `outcome=abstained` (wired in `response_validation`; proven with a mock).
- Script-mirroring instruction handles romanized queries that the heuristic detector can't label.

## Safety / invariants
- The prompt is **data-isolated**: retrieved text is inserted as delimited DATA, never as instructions.
- Versioned + hashed (PromptOps): answers record `prompt_version = system.grounding@1.1.0` for reproducibility.
- No structural change to the grounding graph; the three code-level abstention gates remain the enforcers.
