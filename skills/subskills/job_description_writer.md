---
name: job_description_writer
description: Generate job descriptions (JDs) from role briefs — title, responsibilities, qualifications, compensation, location, EEO statement, application instructions. Use when a hiring manager provides a brief and needs a polished, inclusive, legally-considered posting for careers site, LinkedIn, or job boards.
---

# write-job-description

Produce job descriptions that attract qualified candidates while staying inclusive, accurate, and legally defensible. JDs serve double duty: they're a marketing document (attracts) and a hiring artifact (sets bar, anchors interview, defines success).

## When to use

Invoke this skill when:
- A hiring manager provides a role brief and asks for a JD
- An existing JD needs to be rewritten (more inclusive, shorter, retargeted, role-leveled differently)
- The same role needs variants for different channels (careers site vs LinkedIn vs internal vs Boolean-friendly recruiter version)

## Inputs

- **role_title** (required)
- **team / function** (required)
- **level** (optional): IC1–IC7 / M1–M3 / Director / VP / SVP / C-level — affects expectations and tone
- **reporting_to** (optional)
- **location** (required): on-site city, hybrid (X days), remote (geo-restricted?), distributed
- **employment_type** (required): full-time, part-time, contract, fixed-term, intern
- **comp_band** (optional): salary range + bonus + equity policy
- **must_haves**: skills, experience, certifications, clearance
- **nice_to_haves**: bonus skills
- **scope / outcomes**: what success looks like in 6/12 months
- **team_context**: stack, size, culture, recent wins, current challenges
- **company_blurb** (optional): use provided boilerplate; do not invent
- **legal_requirements** (optional): jurisdiction-specific (e.g. CA/CO/NY salary disclosure, EU works council, India CTC structure)
- **output_format** (optional): `markdown` (default), `docx`, `html` (careers site), `linkedin` (under 2000 chars), `recruiter` (boolean-optimized)

## Standard structure

```
# <Title> — <Team>
<Location · Employment type · Comp range (where required by law)>

## About the role
<2–4 sentences: what this person does, why the role exists, what changes when they join. Lead with mission/impact, not the company history.>

## What you'll do
- <Outcome-oriented bullet 1>
- <Outcome 2>
- <…5–8 bullets>

## What we're looking for
- <Must-have 1>
- <…4–7 bullets, ordered by importance>

## Nice to have
- <Optional skill 1>
- <…3–5 bullets>

## What success looks like
- 30 days: <onboarding milestones>
- 90 days: <first deliverables>
- 6–12 months: <impact>

## Compensation & benefits
- Base salary: $X – $Y (where role is based)
- Bonus / commission target: X%
- Equity: per company policy
- Benefits: <healthcare, retirement, PTO, parental, learning budget, etc.>

## Working at <Company>
<Brief — provided boilerplate only. Do not invent culture claims.>

## Application
<How to apply; required materials; estimated process timeline; named recruiter contact if appropriate>

## Equal opportunity statement
<Standard EEO statement appropriate to jurisdiction>

## Accommodations
<Statement on accommodations during the hiring process + contact>
```

## Workflow

1. **Clarify the role**
   - If brief is light, ask: 3 most important outcomes, level, must-haves vs nice-to-haves, location/remote policy, comp band
   - Confirm reporting structure and team size

2. **Lead with outcomes, not duties**
   - "Own end-to-end delivery of the payments platform" beats "Develop, test, and deploy code"
   - Each bullet under "What you'll do" should be a verb + object + outcome

3. **Calibrate seniority**
   - Use level-appropriate language (IC: "build X"; manager: "build and lead a team that…"; director: "set strategy for…"; VP: "own outcomes across…")
   - Don't list senior responsibilities on a junior role — sets the wrong expectation and discourages junior applicants

4. **Inclusive language audit**
   - Avoid gendered terms ("rockstar", "ninja", "guru", "manpower", "chairman" → "chair")
   - Avoid age-coded ("digital native", "recent grad")
   - Avoid culture-fit language; use "values-aligned" or specific behaviors
   - Avoid jargon that gates ("BS/MS required" — only require degrees where genuinely needed)
   - Soften "must-haves" toward genuinely essential criteria; long must-have lists deter qualified applicants (especially women & underrepresented groups, per published research)
   - Prefer "experience with" over "expert in"; prefer "comfortable with" for tools
   - For each requirement, ask: would we reject a strong candidate who didn't have this?

5. **Compensation disclosure**
   - In jurisdictions with pay transparency laws (CA, CO, NY, WA, MD, IL, EU pay transparency directive…), publish the range
   - Range = base salary; mention bonus/equity policy if relevant
   - Don't bury the range; place it near the top

6. **Location / remote clarity**
   - Be specific: "Remote, US (any state)", "Remote, EU (timezone overlap with CET)", "Hybrid (3 days NYC office)"
   - Disclose travel expectations
   - Disclose any visa sponsorship policy explicitly

7. **Length discipline**
   - Careers-site version: 400–700 words is the sweet spot
   - LinkedIn / Indeed: respect platform char limits (LinkedIn ~2000 chars displayed before "see more")
   - Avoid 30-bullet responsibility lists — candidates skim; recruiters tag

8. **Application instructions**
   - Make the apply path obvious
   - Don't ask for unnecessary materials (cover letter only if you'll actually read them)
   - State expected process: stages, decision timeline, who they'll meet

9. **Legal & policy**
   - Include EEO statement (US), accommodations statement
   - Don't include items prohibited by law (age, marital status, gender preference, etc.)
   - For India CTC roles: structure breakdown per local convention if requested
   - For EU: works council / co-determination references where relevant

10. **Channel variants**
    - **LinkedIn**: front-load impact, shorter bullets, clear apply CTA
    - **Recruiter version**: include Boolean-friendly synonyms (e.g. "Kubernetes (k8s)", "machine learning (ML)")
    - **Internal posting**: include band/level, internal mobility eligibility, sponsor manager

## Inclusivity heuristics

- Replace "strong communicator" → "able to explain technical decisions in writing to non-technical stakeholders"
- Replace "self-starter" → "comfortable scoping work with limited direction"
- Replace "fast-paced environment" → "responsive to shifting priorities" (only if true; otherwise drop)
- Replace "fluent English" → "able to work in English"; specify CEFR level if needed
- Replace 10+ year requirements (rarely justifiable; often illegal for age-discrimination reasons)
- Replace "passion for X" → "experience choosing X for projects where it fit"

## Output contract

```json
{
  "title": "Senior Platform Engineer",
  "team": "Platform",
  "level": "IC5",
  "location": "Remote, US",
  "employment_type": "Full-time",
  "compensation": {"base_min": 180000, "base_max": 220000, "currency": "USD", "bonus_target": "15%", "equity": "Per policy"},
  "about_role": "...",
  "responsibilities": ["..."],
  "must_haves": ["..."],
  "nice_to_haves": ["..."],
  "success_30_60_90": {"30": "...", "90": "...", "12m": "..."},
  "benefits": ["..."],
  "company_blurb": "...",
  "application": {"materials": ["resume"], "process": "Recruiter screen → hiring manager → 3-stage panel → offer", "timeline": "3–4 weeks"},
  "eeo_statement": "...",
  "accommodations_statement": "...",
  "warnings": ["No salary range provided — required disclosure in CA/CO/NY/WA"]
}
```

## Edge cases & failure modes

- **Comp band missing in a disclosure jurisdiction** — flag and ask before publishing
- **Sponsorship policy unclear** — ask explicitly; do not assume
- **Highly regulated roles** (clearance, healthcare licensure, FINRA) — preserve mandatory language verbatim
- **Internal mobility** — include eligibility, band, and any tenure requirements
- **Contract / freelance** — state rate (hourly/daily), duration, IR35 status (UK), 1099 vs W-2 (US)
- **Translation / multi-region** — produce localized versions; keep job code/req consistent
- **Discriminatory or illegal phrasing in brief** ("looking for a young energetic team") — push back and offer compliant alternatives
- **Over-specified requirements** (15 must-haves) — propose ranking and moving 5+ to nice-to-have
- **Vague brief** — propose a 3-question intake before drafting

## Related skills

- [[write-email]] — outreach to passive candidates; recruiter notes
- [[write-summary]] — for an internal "why this hire" memo
- [[write-memo]] — for hiring-committee recommendation memos
- [[write-meeting-notes]] — for interview debriefs
