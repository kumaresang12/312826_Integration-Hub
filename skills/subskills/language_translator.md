---
name: language_translator
description: Cross-language translation with business context preserved — emails, contracts, marketing, technical docs, support content. Handles formal/informal register, regional variants, glossary preservation, named-entity handling, and bidirectional formatting. Use when text needs to land in another language with the right tone and the right terms.
---

# translate-language

Translate between languages while preserving meaning, register, domain terminology, named entities, and document structure. Designed for business contexts where a literal MT pass would lose tone, legal meaning, or brand voice.

## When to use

Invoke this skill when:
- Business communication (email, memo, contract clause, marketing copy, support article, JD, press release) needs translation
- Existing translations need review for register / accuracy / terminology
- Multilingual deliverables need consistent glossary
- A document needs localization (not just translation — date/number/currency/idiom adaptation)

## Inputs

- **text_or_file** (required): source content; route docs via [[read-pdf]] / [[read-docx]] / [[read-webpage]]
- **source_language** (optional): auto-detect default
- **target_language** (required): ISO 639 + region (e.g. `pt-BR` vs `pt-PT`, `es-MX` vs `es-ES`, `zh-CN` vs `zh-TW`)
- **register** (optional): `formal`, `neutral` (default), `informal`, `marketing`, `legal`, `technical`
- **domain** (optional): contract, marketing, support, technical, HR — drives terminology
- **glossary** (optional): mandatory term mappings (brand, product names, regulated terms)
- **do_not_translate** (optional): proper nouns, code, product names, trademarks
- **preserve_formatting** (optional): markdown, HTML tags, placeholders (`{name}`, `%s`) — preserve verbatim
- **output_format** (optional): `markdown` (default), preserve source file format, side-by-side, json

## Workflow

1. **Detect language + variant**; confirm if ambiguous (Norwegian Bokmål vs Nynorsk; Brazilian vs European PT)
2. **Pre-process** — extract preserve-as-is items (placeholders, code blocks, URLs, emails, hashtags, product names) → tokens
3. **Translate by segment** — sentence/paragraph level; respect heading vs body register
4. **Apply glossary** — mandatory mappings override MT defaults
5. **Localize, not just translate**:
   - Dates: `5/12/2026` → DD/MM/YYYY for most non-US locales
   - Currency: format per locale; preserve original alongside if material
   - Numbers: thousands separators (`1,234.56` US vs `1.234,56` DE vs `1 234,56` FR)
   - Idioms: replace with target-language equivalent; never literal
   - Units: convert if user requests (imperial ↔ metric)
   - Quotation marks: `"…"` (en) vs `«…»` (fr) vs `„…"` (de)
6. **Register & honorifics** — formal `Sie/usted/vous`, T-V distinction, Japanese keigo level, Korean honorific level; default formal in business contexts
7. **Named entities** — keep in original script with transliteration where helpful; preserve in glossary if recurring
8. **Bidirectional text** — preserve RTL direction (Arabic, Hebrew) including embedded LTR strings
9. **Post-edit pass**:
   - Reads naturally in target (back-translation sanity check on critical phrases)
   - Glossary terms applied consistently
   - Placeholders/tags intact and in correct positions
   - Tone matches register
10. **Surface ambiguities** — flag source-language ambiguities resolved by guessing (let user confirm)

## Domain rules

- **Legal**: literal preservation > fluency; never paraphrase defined terms; note that translation is for working purposes and binding version is the source language unless the user says otherwise
- **Marketing**: transcreation — meaning + emotional impact > literal; flag big departures
- **Technical / API docs**: preserve code, parameter names, error strings verbatim; translate only prose
- **Medical / safety / regulatory**: extra care; recommend native-speaker SME review
- **HR / employment**: jurisdiction-specific terms have legal meaning (e.g. `redundancy` UK vs `layoff` US)

## Output contract

```json
{
  "source_lang": "en-US",
  "target_lang": "de-DE",
  "register": "formal",
  "translation": "...",
  "back_translation_check": "...",
  "glossary_applied": [{"source": "Acme Platform", "target": "Acme Platform"}],
  "preserved_tokens": ["{user_name}", "https://..."],
  "ambiguities_flagged": [
    {"source": "schedule", "options": ["Zeitplan (timetable)", "planen (verb)"], "chosen": "...", "reason": "..."}
  ],
  "warnings": ["Legal binding remains source language unless user confirms otherwise"]
}
```

## Edge cases & failure modes

- **Idioms / humor** — paraphrase to preserve meaning; flag departures
- **Puns / wordplay** — usually untranslatable; offer transcreation alternative + literal + note
- **Multi-script / mixed-language source** — preserve mixed-script segments verbatim
- **Code-switching** — preserve switches if they carry meaning; otherwise normalize
- **Regulated language (drug names, legal terms)** — use official translated terms (EMA, EU official translations)
- **Trademarks / brand names** — never translate; preserve trade dress
- **Inclusive language** — target language may not have parallel gender-neutral constructs; use established conventions (es: `todes`, `todxs`, `todos y todas`; de: `:in` or `*in`) only if requested
- **Sensitive content / political naming** — Taiwan/Republic of China, Persian Gulf, Macedonia/North Macedonia — use the source's choice and flag
- **Right-to-left** — ensure punctuation positions correct; flag fonts that may not render
- **Machine translation hallucinations** — common with low-resource languages; reduce confidence
- **Legal documents** — recommend native-jurisdiction counsel review

## Disclaimers

- Translation may not preserve legal binding force; source remains authoritative unless user confirms otherwise
- For regulated, safety-critical, or court documents, require native SME review
- AI-generated; verify for high-stakes use

## Related skills

- [[translate-jargon]] — for technical-to-plain (same-language)
- [[transform-style]] — for tone adjustment without language change
- [[read-pdf]] / [[read-docx]] / [[read-webpage]] — to ingest source
- [[write-email]] — when the output is itself an email
