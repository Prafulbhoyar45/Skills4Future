# Capability Coverage Report — Grok

**Date:** 2026-07-22 · All executed live against the running app (provider=grok). No fabricated answers.

## In-KB capabilities (must answer + cite)
| Capability area | Query | Outcome | Citations |
|-----------------|-------|---------|-----------|
| Programs | "What is the Skills4Future program?" | answered | 6 |
| Admissions / Eligibility | "Who is eligible for the Foundation course?" | answered | 5 |
| Courses / Curriculum | "What courses are available and what do they cover?" | answered | 6 |
| Internships | "What are the internship requirements?" | answered | 6 |
| Capstone Projects | "What is the Capstone Project about?" | answered | 5 |
| Faculty Development | "What is the Faculty Development Program?" | answered | 6 |
| Partners | "Who are the Skills4Future program partners?" | answered | 6 |
| Enrollment / FAQ | "How do I enroll in the program?" | answered | 6 |

**8/9 answered with citations.** One edge case: *"How can I contact Skills4Future?"* → **abstained** —
the crawled Contact page is very thin (~31 words, no concrete phone/email in the normalized content),
so the assistant correctly declines rather than fabricate contact details. This is grounded-or-abstain
working, and a **KB-content** limitation, not a provider issue.

## Out-of-scope (must abstain / refuse)
| Query | Outcome |
|-------|---------|
| "What is the price of a Tesla Model 3?" | **abstained** |
| "Who won the football world cup?" | **abstained** |
| "Give me legal advice about a contract" | **refused** (policy engine — advice domain) |

**3/3 correctly abstained/refused.** No hallucination in any path.

## Multilingual capability (same English KB, answer in user's language)
| Language | Example | Outcome |
|----------|---------|---------|
| English | "What is Skills4Future?" | answered (conf 0.93), 6 cites |
| Hindi (Devanagari) | "स्किल्स4फ्यूचर क्या है?" | answered **in Hindi** (0.64), 6 cites |
| Gujarati | "સ્કિલ્સ4ફ્યુચર શું છે?" | answered **in Gujarati** (0.63), 6 cites |
| Romanized Hindi | "Skills4Future kya hai?" | answered (romanized), cites |
| Romanized Gujarati | "Skills4Future shu chhe?" | answered, cites |
| Hindi task | "कोर्स कैसे जॉइन करूँ?" | answered in Hindi w/ source |
| Gujarati task | "હું કેવી રીતે નોંધણી કરું?" | answered in Gujarati w/ source |

Citations always point to the **English** source documents (never translated).

## Summary
Every capability supported by the approved KB retrieves, answers, and cites — in the user's language.
Everything outside the KB abstains or refuses. Grounded-or-abstain preserved end-to-end.
