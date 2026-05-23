---
name: survey_analyzer
description: Synthesize open-ended survey responses into themes, sentiment, representative quotes, and prioritized insights. Combines qualitative coding with quantitative sentiment and frequency. Use for employee engagement surveys, customer NPS verbatims, product research, post-mortems, exit interviews — anywhere free-text responses need to become structured findings.
---

# analyze-survey

Turn free-text survey responses into a structured, defensible analysis: themes with frequency, sentiment, representative quotes, and prioritized insights. Designed for ENPS / customer NPS verbatims, product research, post-launch surveys, exit interviews, and any qualitative response data.

## When to use

Invoke this skill when:
- A survey has open-ended (free-text) responses that need synthesis
- An ENPS / pulse / engagement survey needs verbatim analysis
- NPS / CSAT comments need themed clustering
- Product research / UX research interviews need cross-respondent synthesis
- Post-mortem surveys need root-cause themes
- Exit interview data needs trend analysis

For closed-ended numeric data only, [[analyze-spreadsheet]] is sufficient. This skill specializes in the qualitative layer.

## Inputs

- **responses** (required): CSV/Excel/JSON with one row per respondent and one or more open-text columns; route through [[read-xlsx]] / [[read-pdf]] if needed
- **questions** (required): the survey question(s) being analyzed
- **respondent_attributes** (optional): role, team, geography, tenure, segment — for cross-cut analysis
- **closed_ended_scores** (optional): numeric scores (NPS, CSAT, Likert) to correlate with themes
- **mode** (optional): `themes` (default), `sentiment`, `cross_cut`, `change_drivers`, `verbatim_quotes`, `full`
- **theme_taxonomy** (optional): predefined themes to code against (else inductive)
- **anonymity** (required): `anonymous` (do not echo names / identifying details) or `attributable`
- **output_format** (optional): `markdown` (default), `xlsx`, `json`, `presentation_outline`

## Extraction targets

1. **Themes** — recurring topics raised across respondents
2. **Sub-themes** — finer-grained variants within a theme
3. **Frequency** — how many respondents mentioned a theme (and %)
4. **Sentiment per theme** — net positive / neutral / negative
5. **Sentiment intensity** — strong vs. mild
6. **Representative quotes** — 2–4 verbatim examples per theme (anonymized)
7. **Outliers** — singular but consequential responses
8. **Cross-cuts** — themes that differ by segment (team A vs B, tenure cohort, region)
9. **Correlations** — themes that track with high or low closed-ended scores
10. **Change drivers** (longitudinal) — what changed since prior wave
11. **Open questions** — themes that need follow-up qualitative research
12. **Risk signals** — themes suggesting attrition, churn, safety, harassment, legal exposure

## Workflow

1. **Pre-process responses**
   - Clean: strip empty / "N/A" / "no comment" responses; preserve count
   - De-duplicate where the same respondent answered twice
   - Detect language; translate to a single working language (preserve original alongside)
   - Identify responses that are off-topic (and exclude with note)

2. **Initial scan**
   - Skim 20–30 responses to get a feel for vocabulary, common patterns, sentiment distribution
   - Note any surprises that need careful coding (sarcasm, mixed sentiment, idioms)

3. **Coding strategy**
   - **Inductive (no taxonomy)**: build themes bottom-up. Read first batch, draft themes, refine as you go. Aim for 5–12 top-level themes.
   - **Deductive (taxonomy provided)**: code against the provided themes; track responses that don't fit ("Other") and surface as candidates for new themes if frequent
   - **Hybrid**: start deductive, allow new themes to emerge

4. **Code every response**
   - One response can belong to multiple themes (multi-label)
   - For each (response, theme) pair, capture: sentiment (+/0/−), intensity (strong/mild), quote-worthy (Y/N)
   - Be conservative with positive coding when respondent is venting; be conservative with negative coding when respondent is praising

5. **Sentiment analysis**
   - Per response: overall sentiment + per-theme sentiment (a response can be positive overall but negative on one theme)
   - Use context, not just word polarity (sarcasm, negation, comparison)
   - Calibrate: re-code 10% of responses after the first pass; check inter-pass consistency

6. **Quote selection**
   - For each theme, pick 2–4 quotes that are: representative (not extreme outliers), vivid (specific, concrete), anonymizable (no identifying detail)
   - Trim quotes; ellipses for cuts; preserve voice and meaning
   - Always anonymize (no names, no specific projects that identify, no team-of-one details)
   - If a quote can't be safely anonymized, paraphrase or drop

7. **Cross-cut analysis (when attributes provided)**
   - For each theme, compute frequency by segment
   - Surface where one segment is statistically different (e.g. theme appears in 40% of one team's responses vs 5% of others)
   - Warn on small N per segment (don't draw conclusions from <5 responses)

8. **Correlate with closed-ended scores**
   - For each theme, compute average closed-ended score among respondents who mentioned it vs. those who didn't
   - Identify themes that drag scores (theme present → score X% lower) — these are priority improvement areas
   - Identify themes that boost scores — these are strengths to protect

9. **Risk-flag pass**
   - Search for: harassment, discrimination, safety, retaliation, fraud, regulatory violations, suicidal language, threats
   - Surface to HR/legal/safety per the user's escalation policy
   - Do NOT include these in normal theme output if they're rare and sensitive — handle through a separate flagged-issues section

10. **Synthesis & prioritization**
    - Top themes by frequency + impact (correlation with score)
    - "Quick wins" (high impact, narrow scope)
    - "Watch" themes (small frequency but high severity)
    - Themes already trending in prior waves vs. new
    - 3–5 specific recommendations grounded in the data

11. **Output**
    - Executive headline (one paragraph)
    - Top themes with frequency, sentiment, quotes
    - Cross-cuts (where meaningful)
    - Score correlations
    - Risk flags (if any) — handle per escalation policy
    - Recommendations
    - Appendix: full theme list, codebook, methodology

## Coding rigor

- **Sample sizes matter**: themes from <10 responses are signal; <5 are anecdote; <3 are noise (unless severity is high)
- **Confirmation bias**: revisit responses that contradict your themes; resist forcing a tidy story
- **One person, one weight**: each respondent counts once per theme, not per mention
- **Distinguish frequency from importance**: a theme cited by 20% but tied to high churn risk may matter more than a theme cited by 60% about minor preferences
- **Disconfirming evidence**: surface where the data is mixed; don't smooth it
- **Mixed sentiment**: a single response can express both — code both

## Output contract

```json
{
  "survey": {"title": "...", "n_responses": 412, "n_open_text": 398, "questions": ["What would you change about..."]},
  "executive_summary": "Two themes — workload sustainability and career growth clarity — dominate negative sentiment...",
  "themes": [
    {
      "name": "Workload sustainability",
      "description": "Concerns about volume of work and pace; not balance per se, but capacity",
      "frequency": 87,
      "frequency_pct": 21.9,
      "sentiment": {"positive": 4, "neutral": 12, "negative": 71},
      "intensity": "strong",
      "representative_quotes": [
        {"text": "I feel like I'm running just to stand still; we lost two engineers and never replaced them.", "context": "Engineering, mid-tenure"}
      ],
      "score_correlation": {"metric": "ENPS", "delta_when_mentioned": -18},
      "sub_themes": ["Headcount gaps", "Meeting load", "On-call burden"]
    }
  ],
  "cross_cuts": [
    {"theme": "Career growth clarity", "segment": "Tenure 2-4 yrs", "frequency_pct": 41, "vs_overall": 18}
  ],
  "risk_flags": [],
  "recommendations": [
    {"title": "Address engineering headcount gaps", "rationale": "Top theme, strongest score correlation", "owner": "VP Eng", "effort": "L"}
  ],
  "methodology": "Inductive coding with deductive validation against prior wave taxonomy. 10% double-coded for consistency.",
  "warnings": ["Sample size <5 in Region C — cross-cut suppressed"]
}
```

## Edge cases & failure modes

- **Tiny survey (<30 responses)** — themes are tentative; treat as directional, not statistical
- **Highly skewed (mostly 5/5 with "everything is great")** — say so; don't manufacture themes
- **One vocal complainer pattern** — multiple themes from one respondent; weight per respondent, not per mention
- **Mixed languages** — translate but preserve original quotes; idioms may not translate
- **Confidentiality** — for small teams, even anonymized quotes can identify; check anonymizability
- **Risk content** (harassment, threats, suicidal ideation) — escalate per policy; do not include in normal output
- **Pre-coded responses** ("Other: please specify") — combine inductive analysis with the pre-coded options
- **Longitudinal comparison** — compare like-with-like (same question text, similar population); flag any changes that distort comparison
- **Response bias** — respondents are self-selected; flag if response rate is low
- **Leading questions** — flag if the question itself shaped the answers (e.g. "What problems did you encounter?" guarantees negative coverage)
- **Sensitive demographics** — never break out cross-cuts that could re-identify (e.g. by location for small offices)

## Disclaimers (always include)

- Qualitative analysis is interpretive; multiple valid syntheses are possible
- AI-generated themes should be reviewed by a human familiar with the population
- Risk-flagged content should be handled through established escalation channels, not summarized inline
- Action recommendations should be validated with stakeholders before commitment

## Related skills

- [[analyze-feedback]] — closely related; use that for product / customer feedback streams (not formal surveys)
- [[analyze-spreadsheet]] — for closed-ended quantitative analysis
- [[read-xlsx]] — to ingest survey exports
- [[write-report]] — for the full survey readout
- [[write-presentation]] — for the leadership debrief deck
- [[write-summary]] — for the one-page TL;DR
