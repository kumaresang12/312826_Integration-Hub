---
name: jargon_translator
description: Translate within a language — technical jargon ↔ plain language, legal-ese ↔ everyday English, medical-ese ↔ patient-facing, corporate-speak ↔ candid. Use when the meaning is right but the language doesn't match the audience. Different from [[translate-language]] (cross-language) and [[transform-style]] (full tone rewrite).
---

# translate-jargon

Convert content between specialized and everyday registers. Goes both ways: explain complex technical content in plain language, or take plain English and apply correct technical vocabulary for a specialist audience. Preserves meaning; changes only the register and terminology.

## When to use

Invoke this skill when:
- A technical doc needs a customer-facing version
- Legal/contract language needs a plain-language summary for business owners
- Medical content needs a patient version
- Engineering content needs an executive version (and vice versa)
- A customer ticket in plain language needs to become a technical bug report
- Corporate-speak (buzzwords) needs honest, direct rewriting

## Inputs

- **text** (required): source content
- **source_register** (optional): `technical`, `legal`, `medical`, `academic`, `corporate`, `plain`
- **target_register** (required): same set
- **audience** (required): who reads the output (executive, patient, developer, customer, judge, etc.)
- **constraints** (optional): reading level (e.g. 8th-grade Flesch-Kincaid), word limit, must-preserve terms (regulated terminology)
- **glossary** (optional): preferred mappings
- **output_format** (optional): `markdown` (default), side-by-side, glossary appendix

## Workflow

1. **Read for meaning first** — what is actually being said? If the source is unclear, surface the ambiguity rather than guessing.
2. **Identify the load-bearing terms** — distinguish:
   - Terms with no ordinary-language equivalent (must define inline)
   - Terms with a close ordinary equivalent (substitute)
   - Terms that are jargon for jargon's sake (drop or replace)
3. **Pick a strategy**:
   - **Substitution**: replace term with everyday equivalent (`hypertension` → `high blood pressure`)
   - **Definition-in-line**: keep term, define it (`anticoagulant (medicine that thins blood)`)
   - **Reframe**: restructure the sentence around the concept rather than the term
4. **Restructure sentences** — jargon-heavy writing often hides simple meaning behind long sentences; break into shorter, active-voice sentences
5. **Calibrate to reading level** — if target is grade-8, use shorter sentences, fewer Latinate words, concrete nouns
6. **Preserve regulated / safety-critical terms** — drug names, legal terms with statutory definitions, dosages, identifiers — never substitute
7. **Provide a glossary appendix** for any term retained without inline definition
8. **For plain → technical direction**:
   - Identify the underlying technical concept
   - Apply correct vocabulary the specialist audience expects
   - Add precision (units, scope, qualifiers) that plain language elides
   - Maintain the meaning, not invent precision the source didn't have

## Common transformations

| Direction | Example |
|---|---|
| Legal → plain | "Indemnify and hold harmless against any and all claims arising therefrom" → "If a third party sues because of this, the indemnifying party pays our defense and any damages" |
| Technical → plain | "Lateral movement via Kerberos relay using S4U2Self abuse" → "An attacker pretended to be another user inside the network to reach more systems" |
| Medical → plain | "Idiopathic thrombocytopenic purpura" → "Low platelet count with no known cause" |
| Corporate → candid | "We're streamlining our operating model to drive synergies" → "We're cutting jobs to lower costs" |
| Plain → technical (support) | "It crashes when I click save with a Chinese filename" → "App throws unhandled exception when filename contains non-ASCII (CJK) characters in save path" |

## Output contract

```json
{
  "source_register": "legal",
  "target_register": "plain",
  "audience": "Business owner reviewing a vendor MSA",
  "translation": "...",
  "preserved_terms": [{"term": "Force Majeure", "reason": "Defined term in contract"}],
  "inline_definitions": [{"term": "Indemnify", "definition": "Cover the costs if someone sues over this"}],
  "glossary_appendix": [...],
  "reading_level": "Grade 9",
  "warnings": ["Translation is for working understanding; the original legal text governs"]
}
```

## Edge cases & failure modes

- **Loss of precision** — plain language unavoidably loses some precision; flag where it matters
- **Regulated terms** — drug names, statutory terms, safety classifications — preserve verbatim; do NOT translate
- **Numbers vs. language** — keep all quantitative facts unchanged
- **Audience inhomogeneity** — when target audience spans expertise levels, layer (plain summary + technical detail)
- **Marketing fluff** — corporate-speak hides nothing; honest version may be surprisingly short
- **Genuine technical complexity** — sometimes the concept truly cannot be made plain without distortion; say so
- **Cultural / regional plain language** — what's "plain" in one English market isn't in another (UK/US/IN/AU English differ)
- **Patient-facing content** — health literacy varies; aim grade 6–8; recommend clinician review
- **Court-facing content** — legal-ese exists for precision; "plain language summaries" are summaries, not substitutes

## Disclaimers

- Plain-language versions are summaries; the source remains authoritative for legal/regulated contexts
- AI-generated; subject-matter review recommended for safety-critical content

## Related skills

- [[translate-language]] — cross-language
- [[transform-style]] — tone change without register translation
- [[transform-length]] — when also compressing/expanding
- [[write-summary]] — when output should be radically shorter
- [[explain-concept]] — when output is teaching, not translating
