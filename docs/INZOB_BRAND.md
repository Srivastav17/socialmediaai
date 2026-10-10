# InZOB — Brand & Content Documentation

> Content source-of-truth for the AI Social Media Automation pipeline.
> This file gives the post generator everything it needs to write accurate,
> on-brand InZOB posts: what InZOB is, who it's for, how it should sound,
> what to say (content pillars + hooks), and what it must never claim.

---

## 1. What InZOB is (one source of truth)

**InZOB is the AI receptionist + doctor co-pilot + clinic OS for India.** Patients
book on WhatsApp in 11 Indian languages, 24×7; doctors walk into every consult
already briefed with guideline-cited clinical summaries.

It is a single AI-native platform that runs **the front of the clinic** (an AI
receptionist that books, takes payment, sends reminders, handles families) **and
the back of the consult room** (an AI clinical co-pilot that parses every lab
report and prescription, builds a longitudinal record automatically, and hands
the doctor a guideline-cited pre-consultation brief with ICD-10 codes, drug
suggestions, and reasoning chains).

**One platform. One login. Replaces five tools.**

### The 30-second pitch
> InZOB is the AI receptionist, EMR, and clinical co-pilot for Indian clinics. It
> books patients in 11 languages 24×7, parses every lab report and prescription,
> and hands your doctor a guideline-cited pre-consultation brief before every
> consult. Twelve thousand chunks of medical evidence, zero hallucinated
> citations, eleven Indian languages — one platform.

---

## 2. Brand voice & tone

| Attribute | What it means for copy |
|---|---|
| **Confident, not hype-y** | State capabilities plainly. Let the specifics impress; don't add adjectives like "revolutionary." |
| **Evidence-led** | Lean on concrete numbers (11 languages, 12,825 evidence chunks, 24×7, 3× more patients). Numbers are the brand's signature. |
| **Trustworthy / clinical** | This is healthcare. Never flippant about patient safety. Mention guardrails and citations where relevant. |
| **Human & specific** | Use real scenarios ("Patient types 'chest pain'…"). Avoid generic SaaS filler and "AI-slop." |
| **Bilingual by default** | India-first. Hindi/Telugu/regional context is a feature, not an afterthought. |

**Primary color:** `#0EA5A4` (clinical teal — adjust to the real brand hex if different).
**Tagline default:** *"The AI receptionist + doctor co-pilot for Indian clinics."*

---

## 3. Audiences (write to ONE per post)

| Audience | What they care about | Angle |
|---|---|---|
| **Clinic owner / hospital admin** | More patients handled, lower cost, one dashboard | "3× more patients, five tools replaced, one login." |
| **Doctor** | Time saved, prepared consults, trustworthy AI | "Walk into every consult already briefed — every claim cited." |
| **Receptionist / front desk** | Less repetitive work, after-hours coverage | "Handles the WhatsApp messages you don't have time for." |
| **Patient** | Easy booking, own language, no app to install | "Just message your clinic on WhatsApp. We'll handle the rest." |
| **Investor** | Category, moat, India-first wedge | "One AI platform replaces five tools — for every clinic in India." |

---

## 4. Content pillars (rotate these so posts don't repeat)

Each pillar maps to real, shippable features — safe to post about.

### A. Patient-facing AI (the front desk that never sleeps)
- **AI Smart Receptionist** — books appointments at 2 AM, in Hindi, while you sleep.
- **Multilingual Engine** — patient writes in Telugu, InZOB replies in Telugu. 11 Indian languages, zero setup.
- **Family Detection** — "Book for my wife Pooja" → creates her record automatically.
- **Date & Slot Parsing** — "tomorrow at 11", "next Monday", "anytime" — understood, including in Hindi/Telugu.
- **Emergency Detection** — patient types "chest pain" → the assigned doctor's phone buzzes within seconds.
- **Payment Verification** — patient sends a UPI screenshot → InZOB verifies amount, txn ID, and that it isn't a reused image.
- **Symptom Probe** — 3 smart questions tailored to the likely condition, generated from real medical guidelines.
- **Doctor Recommendation** — explains *why* Dr. Sharma, based on symptoms + specialty.

### B. Doctor-facing AI (the consult co-pilot)
- **Pre-Consultation Summary** — patient history, suspected ICD-10 conditions, drug suggestions, all cited.
- **Reasoning Chain with Citations** — click any citation to read the source guideline.
- **Confidence Scoring** — tells the doctor which sections to trust and which to double-check.
- **Trend Analysis (8-section page)** — Executive Summary, Disease Trajectory, Treatment Response, Risk Flags + patient PDF.
- **Lab Trend Analysis** — HbA1c climbing? LDL slipping? Flagged, with a guideline check on escalation.
- **Risk Flagging** — the 2–3 things to act on today, colour-coded at the top.
- **RAG-Grounded Drug Suggestions** — no citation, no suggestion.

### C. Document AI (paperwork → structured data)
- **Lab Report Parser** — drop a report → findings, abnormal values, diagnosis extracted and trended.
- **Prescription Parser** — upload image/PDF → medicines, dosages, patient info structured automatically.
- **Org Knowledge Retrieval** — upload your clinic brochure → the agent answers patient questions about your services and pricing.

### D. Staff-facing AI (the assistant for the team)
- **InZi AI Staff Assistant** — "Book Ridhima with Dr. Sharma tomorrow at 11" → done. 30 tools, 11 languages, voice included.
- **Voice Interface (STT + TTS)** — speak to InZOB, InZOB speaks back.
- **Identity Verification** — 43 Kavyas in your database? The right one gets the right prescription, every time.
- **Follow-Up Engine** — 6 smart templates fire automatically: payments, reminders, feedback.
- **Mood / Sentiment + Hotness Score** — front desk knows who to call first, and who needs a softer touch.

### E. The trust story (safety as a feature)
- **Healthcare RAG Corpus** — every AI claim grounded in NICE, WHO, ICMR, MedlinePlus (12,825 chunks).
- **Citation Cite-Back Enforcement** — hallucinated citations stripped before they reach the doctor.
- **PHI Provider Allowlist** — patient data only touches vetted LLM providers.
- **LLM Router with Failover** — primary model fails → falls over to the next; patients never see an error.
- **Guardrail Library** — no medical advice from the receptionist, no fake bookings, no cross-org writes.

---

## 5. Ready-to-use post hooks (one-liners)

Drop-in opening lines, already in brand voice. Pair each with the matching pillar.

- "Meet the receptionist that books appointments at 2 AM, in Hindi, while you sleep."
- "Your patient writes in Telugu — InZOB replies in Telugu. Eleven Indian languages, zero setup."
- "Patient types 'chest pain' — within seconds, the assigned doctor's phone is buzzing."
- "Your doctor walks into every consult already briefed — history, ICD-10 conditions, drug suggestions, all cited."
- "Drop a lab report — InZOB extracts findings, abnormal values, and feeds them straight into the trend chart."
- "43 Kavyas in your database? InZOB makes sure the right one gets the right prescription, every time."
- "Every AI claim is grounded in NICE, WHO, ICMR and MedlinePlus — no citation, no suggestion."
- "Five tools, three vendors, zero AI — that's the old way. InZOB is the new one."

---

## 6. Taglines (pick by surface)

- **Hero / website:** "The AI receptionist + doctor co-pilot for Indian clinics."
- **Investor:** "One AI platform replaces five tools — for every clinic in India."
- **To a doctor:** "Walk into every consult already briefed."
- **Hospital sales:** "From Hindi WhatsApp to ICD-10 brief — one platform."
- **Patient-facing:** "Just message your clinic on WhatsApp. We'll handle the rest."
- **Receptionist:** "Your AI assistant for the messages you don't have time for."

---

## 7. Proof points (use as credibility, always accurate)

- **11 Indian languages**, native script support.
- **24×7** patient booking on WhatsApp + website — no app to download.
- **12,825 chunks** of medical evidence (NICE, WHO, ICMR, MedlinePlus) behind every AI output.
- **Zero hallucinated citations** — citation enforcement strips fabricated sources.
- **Replaces five tools** (booking bot + scribe + EMR + clinic management + clinical reference).
- Outcomes claimed: front desk handles **3× more patients**; doctors save **~10 minutes per consult**.

---

## 8. Guardrails — what posts must NEVER do

This is a healthcare brand. The generator must respect these hard limits:

- **No medical advice in posts.** InZOB is a clinic tool, not a symptom checker for the public. Never tell readers what condition they have or what drug to take.
- **No invented features.** Only post about capabilities in Section 4. Do not promise integrations, certifications, or outcomes not listed here.
- **No invented metrics.** Use only the numbers in Section 7. Don't fabricate patient counts, accuracy %, or pricing unless added here.
- **No fake compliance claims.** Don't claim HIPAA/regulatory certification unless explicitly documented.
- **No patient names or real PHI.** Illustrative names (Pooja, Kavya, Ridhima) are fine; never imply they are real patients.
- **Respectful of clinicians.** Position AI as a co-pilot that assists doctors, never as a replacement for clinical judgment.

---

## 9. Hashtag bank (pull a relevant subset; pipeline emits ~20 without the `#`)

`HealthcareAI` `DigitalHealth` `HealthTech` `ClinicManagement` `AIinHealthcare`
`MedTech` `WhatsAppForBusiness` `IndianHealthcare` `DoctorTools` `EMR`
`ClinicSoftware` `PatientExperience` `HealthcareInnovation` `AIReceptionist`
`MedicalAI` `Telemedicine` `HealthcareautomationIndia` `SmartClinic`
`PreConsultation` `ClinicalDecisionSupport` `RAG` `MultilingualAI`
`PrimaryCare` `HealthcareForIndia` `AIcopilot` `PracticeManagement`
`AppointmentBooking` `LabReports` `PrescriptionAI` `FutureOfHealthcare`

---

## 10. How this feeds the pipeline

The generator reads `brand.json` for the per-post prompt (see
[config/prompts.py](../config/prompts.py)). To point the pipeline at InZOB,
align `brand.json` with this doc, e.g.:

```json
{
  "brand_name": "InZOB",
  "tone": "Confident, evidence-led, trustworthy, India-first",
  "primary_color": "#0EA5A4",
  "logo": "assets/logo.png",
  "audience": "Indian clinic owners, doctors, and front-desk staff",
  "products": [
    "AI WhatsApp Receptionist (11 languages, 24x7)",
    "AI Pre-Consultation Summary (guideline-cited, ICD-10)",
    "AI Lab Report & Prescription Parser",
    "AI Trend Analysis & Risk Flagging",
    "InZi AI Staff Assistant"
  ]
}
```

For richer, source-grounded posts, feed the relevant **content pillar** (Section 4)
and a **hook** (Section 5) into the prompt, and enforce the **guardrails**
(Section 8) in the system prompt.

---

*Source material: InZOB marketing docs (`INZOB_AI_ONELINERS.md`,
`INZOB_INTRODUCTION.md`) and the InZOB CRM/healthcare codebase. Keep this file
in sync as features ship — only documented capabilities are safe to post about.*
