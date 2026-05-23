---
name: resume_analyzer
description: Score CVs / resumes against role requirements — skills match, experience depth, trajectory, education, certifications, gaps, and signals. Use to triage applicant pools, prepare interview prep notes, or assess a single candidate against a [[write-job-description]]. Bias-aware; recommends fair-hiring practices.
---

# analyze-resume

Read resumes / CVs and score them against a job description or role brief. Produces structured candidate profiles, requirement-by-requirement match, strength signals, risk flags, and interview prep questions. Built for high-volume triage AND single-candidate deep dives. Inclusive by default.

## When to use

Invoke this skill when:
- A hiring manager or recruiter needs to screen a stack of resumes against a role
- A single candidate needs a deep assessment before interviewing
- An interview panel needs prep notes and tailored questions
- Promotion / lateral / internal mobility cases need a structured assessment

## Inputs

- **resume** (required): file (PDF/DOCX) or pasted text; route through [[read-pdf]] / [[read-docx]]
- **role** (required): a JD or role brief — title, level, must-haves, nice-to-haves, scope, success criteria
- **mode** (optional): `triage` (fast, score + short rationale), `deep_assessment` (default for single candidate), `interview_prep`, `compare` (multiple candidates), `panel_brief`
- **bias_mitigation** (optional): `redacted` (strip name, school, address, photo, dates — for blind review) vs `full` (default)
- **calibration_candidates** (optional): a known strong/weak hire's anonymized profile, to anchor scoring
- **output_format** (optional): `markdown` (default), `json`, `xlsx` (for triage of many)

## Extraction targets

1. **Contact & demographics** (do NOT use for scoring; extract for completeness only)
2. **Headline / summary statement** (often candidate's positioning)
3. **Experience** — per role:
   - Company + brief description (industry, size, stage)
   - Title + level
   - Dates (start, end, duration)
   - Location (remote / on-site / city)
   - Scope (team size, budget, P&L, region)
   - Achievements (quantified > qualitative)
   - Technologies / tools used
4. **Education** — institutions, degrees, fields, dates, honors
5. **Certifications & licenses** — issuer, date, expiry
6. **Skills** — explicit lists + skills inferred from achievements
7. **Languages** + proficiency
8. **Publications, patents, talks, open-source contributions** (signal-rich)
9. **Volunteering, leadership outside work** (rounding context)
10. **Gaps & transitions** — unexplained gaps, frequent moves, role downgrades, industry switches
11. **Authorization / location signals** (if disclosed — visa status, geography)

## Scoring framework

For each requirement in the JD, score:
- **Match**: `strong` / `moderate` / `weak` / `none` / `unknown`
- **Evidence**: specific resume bullet / role / achievement
- **Confidence**: high / medium / low (based on evidence specificity)

Then aggregate by category:
- **Must-haves** — pass/fail (all must be `moderate` or better)
- **Nice-to-haves** — count + quality
- **Outcomes / scope** — does prior scope match required scope?
- **Trajectory** — promotions, increasing responsibility, level fit
- **Tenure** — average and pattern; flag unusually short or long
- **Domain / industry** — direct vs. transferable

Final recommendation:
- `advance` (clear pass on must-haves + signals match)
- `advance_with_questions` (pass but specific items to probe)
- `borderline` (mixed; consider against pool)
- `decline` (one or more must-haves not met or critical concerns)
- `decline_strong` (multiple gaps or misrepresentation flags)

Never use a single numeric score as the sole output — accompany with rationale and traceable evidence.

## Workflow

1. **Ingest cleanly**
   - Route PDF/DOCX through read skills
   - For scanned/imaged resumes (still common for international): OCR via [[read-image]]; flag low confidence
   - Reconstruct structure: header → summary → experience → education → skills → other
   - For Europass / non-US formats, expect different ordering

2. **Bias mitigation (when blind review enabled)**
   - Strip: name, photo, home address, school names (replace with "Top-tier engineering school" or similar), graduation dates, employer names if requested
   - Preserve: roles, scope, achievements, skills, certifications
   - Surface this happened in the output

3. **Build the candidate profile**
   - Structured digest of experience, scope per role, key achievements
   - Note total years of relevant experience (compute, don't trust headline)
   - Note level signals (titles, scope, comp band if disclosed)

4. **Match against requirements**
   - For each requirement, search the resume for evidence
   - Quantified achievements > role titles > listed skills (most reliable → least)
   - Distinguish "used X" from "owned X" from "delivered measurable outcome with X"
   - For experience requirements, count actual years (not just role count)

5. **Trajectory & tenure**
   - Promotion velocity: are they progressing?
   - Tenure pattern: <18mo across multiple roles = flag (with charity — could be M&A, layoffs, contractor)
   - Lateral moves: question why
   - Long tenure in one company: stability OR stagnation — context matters

6. **Achievement quality**
   - Quantified: "Reduced AWS spend by 32% over 2 quarters" — strong
   - Action-oriented but unquantified: "Led migration to microservices" — moderate
   - Vague: "Worked on cloud projects" — weak
   - Look for action verbs + measurable outcome + scope context

7. **Red flags (with charity — surface for verification, not rejection)**
   - Unexplained gaps > 6 months (could be parenting, illness, sabbatical, layoff, education)
   - Title inflation (incompatible with stated scope)
   - Skills claimed but no evidence in experience
   - Date inconsistencies (overlapping full-time roles, education before high-school age)
   - Education claims at hard-to-verify institutions
   - Buzzword soup with no specifics

8. **Strength signals (positive amplifiers)**
   - Quantified outcomes
   - Cross-functional scope
   - Building 0→1 vs. operating at scale (match to the role's need)
   - Mentioned in publications, patents, OSS commits
   - Stable progression in respected orgs
   - Specific tech matching the stack exactly

9. **Inclusivity considerations**
   - Do NOT penalize: career gaps for caregiving, non-linear paths, non-traditional education, multiple short roles during a bad market window, lack of "polish" in writing for non-native English candidates
   - DO consider: transferable skills from other industries, evidence of growth, adaptability
   - Flag if the JD's must-haves are overly restrictive vs. the role's actual needs (this often is the bias)

10. **Outputs**
    - Single candidate: profile + match matrix + recommendation + interview questions
    - Triage: ranked table with one-line rationale per candidate
    - Panel brief: deep dive + 5–10 tailored questions per interviewer (technical / behavioral / scope)

## Interview question generation

For each candidate, generate 5–10 targeted questions:
- **Verification**: "Walk me through how you measured the 32% AWS savings — what was the baseline?"
- **Depth probes**: "When you led migration to microservices, what was the team size and what broke first?"
- **Gap-fill**: "Tell me about a time you had to do X (the must-have they don't show)"
- **Trajectory**: "What's pulling you out of [current role] now?"
- **Counterfactual**: "If you could redo one decision from the [project], what would it be?"
- **Behavioral (STAR)**: use STAR format for behavioral questions

Avoid: questions about protected characteristics, family status, age, citizenship (unless required for the role), religion, political views.

## Output contract

```json
{
  "candidate_id": "C-001",
  "candidate_name": "[redacted if blind]",
  "role": "Senior Platform Engineer · IC5",
  "summary_profile": "10 yrs distributed systems; led platform team of 8; scaled to 10M MAU at <prior co>",
  "match_matrix": [
    {"requirement": "8+ yrs backend distributed systems", "match": "strong", "evidence": "Senior Eng → Staff at Acme (5 yrs), Lead at Beta (3 yrs)", "confidence": "high"},
    {"requirement": "Kubernetes operator development", "match": "weak", "evidence": "Mentions k8s usage; no operator authoring", "confidence": "medium"}
  ],
  "trajectory": {"years_experience": 10, "promotion_velocity": "above_average", "tenure_pattern": "stable"},
  "strength_signals": ["Quantified outcomes throughout", "OSS contributions to relevant projects", "Cross-team scope"],
  "concerns": ["No prior team-of-team leadership; role calls for mentoring multiple seniors"],
  "red_flags": [],
  "recommendation": "advance_with_questions",
  "rationale": "Strong technical fit; verify mentoring scope and operator depth in interview",
  "interview_questions": [
    {"type": "depth", "question": "Walk through the design of the operator you built at Acme; what failed in v1?"}
  ],
  "blind_review_applied": false,
  "disclaimer": "Generated assessment; final decisions require human review. Do not use as sole basis for hiring."
}
```

## Edge cases & failure modes

- **International formats** (Europass, multi-page CVs with photos and DOB) — extract content; ignore DOB/photo for scoring
- **Academic CV** (12+ pages, publications, grants, courses taught) — different scoring; emphasize research output and teaching for academic roles
- **Government / clearance** — preserve clearance level disclosure; verify currency
- **Career switchers** — score transferable skills explicitly; don't penalize for industry change if the JD allows it
- **Returnships / career re-entry** — surface gap context if disclosed; do not penalize gap itself
- **Generated / AI-written resumes** — buzzword soup with no specifics; surface for verification rather than auto-reject
- **Translated resumes** — preserve original language CV; flag any nuance lost in translation
- **Multiple resumes from same candidate** (tailored variants) — use the most recent unless the user specifies
- **Internal candidates** — combine resume + performance data (if user provides); apply same framework consistently
- **Equity / inclusivity** — if the matrix penalizes too many candidates from one demographic, flag the JD for review; restrictive must-haves often encode bias
- **GDPR / data protection** — handle candidate data with care; do not retain beyond the engagement
- **Reference checks / background** — outside scope; recommend separate process

## Disclaimers (always include)

- AI-generated assessment; biases may be present; final hiring decisions require human review
- Do not use as sole basis for hire/no-hire
- Comply with applicable equal opportunity, GDPR, and disclosure laws
- A "decline" recommendation is a recommendation against advancing in this process, not against the candidate

## Related skills

- [[read-pdf]] / [[read-docx]] — to ingest resumes
- [[write-job-description]] — to clarify what's being matched against
- [[write-email]] — to send rejection / advance-to-interview notes
- [[write-meeting-notes]] — to capture interview debriefs and integrate back
- [[write-memo]] — for hiring-committee recommendation memos
