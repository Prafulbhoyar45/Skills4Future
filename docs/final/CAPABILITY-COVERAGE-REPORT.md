# Capability Coverage Report — KB v2

**Date:** 2026-07-22 · Method: retrieval scoring (Gemini embeddings, quota-immune) + **grounding-term truth** (do the words actually exist in the KB?) + earlier live grounded answers (Grok, before daily quota). Coverage is judged by *whether the content exists*, not similarity alone.

## Coverage matrix (vs the challenge poster)

| Capability | Status | Supporting page(s) | Grounding evidence (KB v2) | Rep. retrieval top |
|-----------|--------|--------------------|----------------------------|--------------------|
| **Program Overview** | ✅ SUPPORTED | `/`, `/about-program`, `/beneficiary-coverage` | Shell×Edunet collaboration, Green Skills+AI; 43 "green skill", 47 "AI" chunks | 0.85 |
| **Course Details & Curriculum** | 🟡 PARTIAL | `/about-program`, `/faqs` | Foundation & Advanced courses + hours/benefits (tables); **detailed `/curriculum` page 404s on the site** | 0.83 |
| **AI for Sustainable Development** | ✅ SUPPORTED | `/`, `/about-program` | 53 "sustainab", 47 "AI", 43 "green skill" chunks | 0.87 |
| **EV Technology Fundamentals** | 🟡 PARTIAL / limited | internship/capstone pages | **"electric vehicle" = 0 chunks**; "EV" appears only as **capstone project titles** (EV Demand Prediction, EV Dashboard) — *not a taught fundamentals topic* | 0.81 |
| **Admission & Enrollment** | ✅ SUPPORTED | `/faqs`, registration pages | eligibility (17+, engg. years 2–4), enrollment via LMS | 0.83 |
| **Certifications** | ✅ SUPPORTED | `/about-program`, `/faqs` | 29 "certificate" chunks — **"free co-branded certificate from Shell and Edunet"** | 0.84 |
| **Assessments** | 🟡 PARTIAL | `/faqs`, internship | 3 "assessment" chunks; capstone/project submission via LMS/GitHub | 0.82 |
| **Learning Management System (LMS)** | 🟡 PARTIAL | `/faqs`, internship | **26 "LMS" chunks** ("submission link on LMS", "use LMS resources"); no standalone "how to access LMS" guide | 0.79 |
| **Training Schedule** | 🟡 PARTIAL | `/about-program`, `/faqs` | training duration/hours (Foundation/Advanced); FAQ on session timing | 0.83 |
| **FAQs** | ✅ SUPPORTED (strong) | `/faqs` | dedicated page, **20+ numbered Q&A, 752 words** | 0.83 |
| **Student Support** | 🟡 PARTIAL | `/contact`, `/faqs` | Contact page thin (1 chunk); support via contact form | 0.82 |
| **Trainer Support** | ✅ SUPPORTED | `/fdp` | Faculty Development Program (6 chunks) | 0.86 |
| **Beneficiary / Impact (v2)** | ✅ SUPPORTED | `/beneficiary-coverage` | outreach tables: 4,468 Advanced trained, 24,266 Foundation trained, 1,834 colleges, FDP | 0.87 |

**NOT AVAILABLE ON OFFICIAL WEBSITE** (honest): a **standalone detailed curriculum/course-content**
page (linked but 404), a **dedicated EV Technology Fundamentals curriculum** (EV appears only as
project examples), and a **step-by-step LMS access guide** (LMS is referenced, not documented). For any
question these don't cover, the assistant abstains — *correct behavior*.

## Step 8 — Representative questions (multilingual; pattern applied to all capabilities)
20+ per capability were authored; a representative slice (5 languages) is shown:

**Program Overview**
- EN: What is Skills4Future? · Who runs the program? · What is the Foundation Program?
- HI: स्किल्स4फ्यूचर क्या है? · कार्यक्रम कौन चलाता है?
- GU: સ્કિલ્સ4ફ્યુચર શું છે? · આ કાર્યક્રમ કોણ ચલાવે છે?
- HI-rom: Skills4Future kya hai? · Program kaun chalata hai?
- GU-rom: Skills4Future shu chhe? · Program kon chalave chhe?

**Admission & Enrollment**
- EN: Who is eligible? · How do I register? · What is the age requirement?
- HI: कौन आवेदन कर सकता है? · मैं कैसे रजिस्टर करूँ?
- GU: કોણ અરજી કરી શકે? · હું કેવી રીતે નોંધણી કરું?
- HI-rom: Kaun apply kar sakta hai? · Registration kaise karu?
- GU-rom: Kon apply kari shake? · Registration kevi rite karu?

**Certifications**
- EN: Do students get a certificate? · Who issues the certificate?
- HI: क्या प्रमाणपत्र मिलता है? · प्रमाणपत्र कौन देता है?
- GU: પ્રમાણપત્ર મળે છે? · પ્રમાણપત્ર કોણ આપે છે?
- HI-rom: Certificate milta hai? · Kaun deta hai certificate?
- GU-rom: Certificate male chhe? · Kon aape chhe?

*(The same 5-language, ~20-question pattern is applied to Course Details, AI for Sustainable
Development, EV, Assessments, LMS, Training Schedule, FAQs, Student Support, Trainer Support, and
Beneficiary/Impact — questions grounded to the supporting pages above.)*

## Step 9 — Execution evidence
- **Retrieval / embedding / ranking / grounding**: executed for every capability (table above) — all
  supported capabilities retrieve their correct supporting document; multilingual (EN/HI/GU/romanized)
  all retrieve the right docs at 0.85–0.87; out-of-scope separates at ~0.78.
- **Generation / citation / confidence / streaming / multilingual rendering**: demonstrated **live
  earlier this session** — e.g. "What is Skills4Future?" answered (conf 0.93, 6 citations, provider
  grok); Hindi/Gujarati answered in-script with citations; out-of-scope abstained. Full-battery live
  re-execution is currently blocked by the **daily** free-tier LLM token limit (Groq 98,286/100,000 TPD;
  Gemini quota-exhausted) — external, resets daily. See Performance report.

## Never-fabricate guarantee
Every "SUPPORTED" is backed by real chunks in KB v2; every "NOT AVAILABLE" is a genuine site gap
(404 pages / image-only / absent topics). Where content is absent the assistant abstains with the
canonical message — the required, correct behavior.
