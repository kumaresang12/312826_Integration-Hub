---
name: bias_auditor
description: Scan content for biased language — gender, age, race / ethnicity, disability, socioeconomic, geographic, ideological — and other inclusion / equity issues. Use for JDs, marketing, public statements, policies, training material, internal comms. Surfaces patterns + specific fixes; not a one-pass purify.
---

# audit-bias

Scan text (and increasingly visuals / data) for language patterns that exclude, stereotype, or otherwise carry bias. Generate findings with specific recommendations rather than vague flags. Distinct from offensive-content moderation: this skill addresses subtle exclusion in professional content, not gross violations.

## When to use

Invoke this skill when:
- A job description needs an inclusivity audit before posting
- Marketing copy / brand voice is being reviewed
- A public statement or policy needs fairness review
- Training / learning material needs equity audit
- Internal comms (announcements, all-hands transcripts) need review
- Customer-facing content needs an accessibility / inclusivity pass
- AI-generated content needs a bias filter before publishing

## Inputs

- **content** (required): text / images / dataset
- **type** (optional): `jd`, `marketing`, `policy`, `training`, `comms`, `customer_facing`, `ai_output`
- **lens** (optional): focus areas — `gender`, `age`, `race_ethnicity`, `disability`, `socio_economic`, `geographic`, `ideological`, `accessibility`; default = all
- **brand_voice_guide** (optional): user-provided guide to honor
- **strictness** (optional): `audit` (flag for review) vs `rewrite` (propose fixes inline)
- **output_format** (optional): `markdown` (default), `annotated_document`, `xlsx`, `json`

## Categories audited

### Gender
- Gendered pronouns where neutral works (use they/them or restructure)
- Gendered job titles (chairman → chair; manpower → workforce; salesman → salesperson)
- Gendered terms with no neutral basis (rockstar / ninja / guru — coded masculine)
- Default-male examples / pronouns
- Diminutive forms (gal, girl in professional context)
- "Female engineer" vs "engineer" framing (mentioning gender only when non-default)

### Age
- Age-coded language ("digital native", "young dynamic", "recent grad", "energetic")
- Years-of-experience requirements that exceed role need (often age-discriminatory)
- Stereotypes about generations
- Tech / culture assumptions (e.g. "you'll fit our young culture")

### Race / ethnicity
- Loaded terms (master/slave for tech — use primary/replica; whitelist/blacklist — use allowlist/denylist; grandfathered — legacy)
- Stereotyped imagery in examples
- Assumption of cultural reference / language
- "Articulate" / "well-spoken" (often coded for people of color)
- "Urban" used as ethnic code
- Tokenizing examples (one representative)

### Disability
- "Suffers from" / "afflicted by" — use "has" or "lives with"
- "Wheelchair-bound" → "wheelchair user"
- "Crazy" / "insane" / "lame" / "dumb" used metaphorically
- "Blind to" / "deaf to" used metaphorically
- "Special needs" — context-dependent; usually "disabled" or specific
- Person-first vs identity-first (varies by community — autism, deaf, blind communities often prefer identity-first; many disabled people prefer person-first)
- Accessibility claims (e.g. "intuitive UI") without evidence

### Socioeconomic
- Assumed home ownership, two-parent household, college education
- "Cultural fit" without specifics
- Class-coded language (preppy, scrappy, blue-collar as stereotype)
- Cost assumptions ("you'll want to buy the X version")

### Geographic
- US-centric defaults (date formats, units, holidays)
- "Third world" / "developing" — use "low-income" / "middle-income" or name countries
- Assumed time zones
- Single-region examples in global content

### Ideological / political
- Assumed shared values in business content
- Loaded framing on contested topics
- "Common sense" framing for contested positions

### Accessibility (related)
- Reading level (Flesch-Kincaid, sentence length, syllable count)
- Acronym density without definition
- Jargon without translation
- Color-only signal in mixed-text content
- Alt-text presence for images

## Workflow

1. **Read for context** — what's this content for? Audience? Brand voice constraints?
2. **Pattern scan** — flag occurrences of known biased language
3. **Contextual judgment** — same word can be appropriate (e.g. "guys" in informal team context) or off (in policy document); evaluate use, not just word
4. **Pattern-level findings** — beyond word-level, look at:
   - Default examples (who is the "user" in your examples? Usually male in tech)
   - Representation (when you give multiple examples, is there diversity?)
   - Assumption stack (what is presumed about the reader's life situation?)
5. **Inclusivity heuristics for JDs** (specifically):
   - Long must-have lists (deters underrepresented applicants)
   - Gendered "rockstar" language
   - "Strong communication" without defining what kind
   - Age-coded "digital native"
   - Unnecessary degree requirements
6. **For each finding**:
   - Location (line / paragraph)
   - Category
   - Issue description
   - Severity (high / medium / low)
   - Specific suggested rewrite (not just a flag)
   - Rationale
7. **Brand-voice harmony** — recommendations should preserve brand voice; don't homogenize
8. **Surface patterns** — if 8 of 10 examples use "he", flag the pattern, not just each instance
9. **Output**
   - Findings register
   - Annotated document or rewrite
   - Pattern-level recommendations
   - Note on context-dependent items

## Heuristic substitutions (defaults, not laws)

| Avoid | Prefer |
|---|---|
| He / his (default) | They / their; or restructure |
| Manpower | Workforce, staff |
| Chairman | Chair, chairperson |
| Salesman | Salesperson, account executive |
| Rockstar / ninja / guru | Skilled / accomplished / expert |
| Whitelist / blacklist | Allowlist / denylist |
| Master / slave (tech) | Primary / replica; controller / agent |
| Grandfathered | Legacy / pre-existing |
| Crazy / insane (idiom) | Surprising / unexpected |
| Lame / dumb (idiom) | Boring / weak / poor |
| Suffers from | Has / lives with |
| Wheelchair-bound | Wheelchair user |
| Third world | Low-income / specific country |
| Digital native | Comfortable with digital tools |
| Young / dynamic culture | Collaborative / fast-paced |
| Strong communication | "Able to explain technical decisions in writing" |

## Output contract

```json
{
  "content_type": "jd",
  "summary": {
    "total_findings": 14,
    "high": 3,
    "medium": 7,
    "low": 4,
    "patterns_identified": 2
  },
  "findings": [
    {
      "id": "B-001",
      "location": "Paragraph 2, line 4",
      "category": "gender",
      "severity": "medium",
      "issue": "Use of 'rockstar' — coded masculine; research shows reduces applications from women",
      "suggested_rewrite": "Replace 'rockstar engineer' with 'experienced engineer'",
      "original": "We're looking for a rockstar engineer to lead our platform team",
      "rewrite": "We're looking for an experienced engineer to lead our platform team"
    },
    {
      "id": "B-007",
      "location": "Requirements list",
      "category": "age",
      "severity": "high",
      "issue": "'10+ years experience' requirement is excessive for the listed scope; may screen out younger qualified candidates and could be age-discriminatory in some jurisdictions",
      "suggested_rewrite": "Replace with '6+ years' or 'demonstrated ability in X, Y, Z'"
    }
  ],
  "patterns": [
    {"pattern": "All 4 example user personas are male", "recommendation": "Diversify examples"},
    {"pattern": "9 requirements listed as 'must-have' — likely deters applications", "recommendation": "Move 4 to 'nice-to-have'"}
  ],
  "annotated_document_path": "...",
  "context_notes": [
    "'Guys' in team Slack context may be acceptable per team norm; flagged for awareness",
    "Person-first vs identity-first preference varies; check with community for disability-focused content"
  ]
}
```

## Edge cases & failure modes

- **Context-dependent words** — same word is appropriate or not based on use; don't auto-rewrite without context
- **Reclaimed language** — communities reclaim terms for in-group use; bias audit should not police community speech
- **Identity-first vs person-first** — varies; autism, deaf, blind communities often identity-first
- **Brand-voice tension** — distinctive voice may include casualness or edge; preserve where appropriate
- **AI-generated content** — often has subtle defaults (gendered defaults, US-centric); audit deeper
- **Multi-language content** — bias patterns differ across languages; not all heuristics translate
- **Disagreement on framing** — contested social topics; flag with context, do not impose framing
- **Over-correction** — sterile, homogenized language; preserve voice
- **Marketing-honest tension** — vivid language risks coded terms; substitute with precision
- **Required legal / regulated language** — sometimes biased-sounding terms are mandated (rare); flag for review
- **Visual content** — text audit doesn't catch image bias; pair with image review
- **Data / dataset bias** — feature distributions; out of scope for this skill, refer to model evals

## Disclaimers

- Bias audit findings are recommendations; final language is the author's choice
- "Bias" is context-laden; reasonable people disagree on edge cases
- Community-preferred language evolves; check current guidance
- Not legal advice for employment discrimination compliance

## Related skills

- [[write-job-description]] — runs an inclusivity audit by default
- [[transform-style]] — rewriting tone broadly
- [[translate-jargon]] — for accessibility / reading-level adjustments
- [[verify-claims]] — for factual review separate from bias
- [[communicate-stakeholder]] — when content lands differently across audiences
