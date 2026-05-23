---
name: summary_writer
description: Executive summaries and TL;DRs at configurable depth — from one-line to multi-page. Compress reports, decks, meetings, threads, papers, or transcripts faithfully. Use when the user asks to "summarize", "give me the TL;DR", "shorten", or "extract the key points". Different depths for different readers (skim / inform / brief).
---

# write-summary

Compress source material into faithful, audience-appropriate summaries at one of several depth levels. Summaries preserve the source's facts and emphasis — they are NOT an opportunity to insert new opinion. Different from [[write-memo]] (decision-oriented) and [[write-report]] (analytic).

## When to use

Invoke this skill when:
- The user asks to "summarize", "shorten", "condense", "compress", "give the gist", "TL;DR", "boil this down"
- A long input must be brought to a digestible length for a specific reader or downstream skill
- Multiple sources need a unified abstract
- A meeting / call transcript needs a recap (chain from [[read-audio]])

## Inputs

- **source** (required): file(s), URL(s), pasted text, or a prior skill's output
- **depth** (optional): `one_line`, `tldr` (≤3 sentences), `paragraph` (≤150 words), `executive` (≤1 page), `brief` (≤3 pages, default for long sources)
- **audience** (optional): exec, technical, customer, regulator, general — affects vocabulary
- **focus** (optional): a specific angle ("focus on financial impact", "what changed since v1")
- **preserve** (optional): structures to keep — numbers, dates, names, action items, decisions, quotes
- **output_format** (optional): `markdown` (default), `plaintext`, `bullets`, `json`

## Depth levels

| Level | Length | Use case |
|---|---|---|
| `one_line` | ≤25 words | Subject lines, chip labels, search results |
| `tldr` | ≤3 sentences | Top of an email, opening of a doc |
| `paragraph` | ≤150 words | Abstract, executive summary section |
| `executive` | ≤1 page (~500 words) | Standalone exec summary; precedes a longer doc |
| `brief` | ≤3 pages (~1500 words) | Briefing note for someone who won't read the full source |
| `digest` | structured bullets, no length cap | Weekly roundup of many small items |

## Workflow

1. **Confirm depth and audience**
   - If user says "summarize this 200-page report" without specifying, default to `executive` and offer to drill deeper
   - For multi-source inputs, ask whether they want a unified summary or per-source summaries

2. **Read fully before compressing**
   - If source is multiple files, route each through the right [[read-*]] skill first
   - Build an internal outline of the source: claims, evidence, conclusions, action items
   - Note source's voice / register — a summary should match, not flatten

3. **Identify the load-bearing content**
   - What would the reader regret not knowing?
   - What numbers / dates / names / decisions are essential?
   - What was the source actually arguing or reporting?
   - What was tangential and can be dropped?

4. **Write outside-in**
   - One-line first: state the single most important thing
   - Then the supporting 2–4 claims
   - Then evidence / examples / qualifiers
   - At each depth, you're adding detail to the prior level — not rewriting

5. **Faithfulness checks**
   - Every claim in the summary maps to something in the source
   - Do NOT invent numbers, dates, owners, or causal claims that aren't in the source
   - If the source hedges, the summary hedges
   - If the source contradicts itself, surface that — don't smooth it over

6. **Preserve key structures**
   - Numbers with units and time periods
   - Names spelled as in source
   - Direct quotes when the wording is itself the point (≤25 words; with attribution)
   - Action items, decisions, deadlines — never drop these silently

7. **Audience calibration**
   - Exec: lead with impact; drop methodology
   - Technical: keep mechanism; drop business framing
   - Customer: drop internal jargon; preserve commitments
   - Regulator: literal; avoid characterization

8. **Cut ruthlessly**
   - Remove throat-clearing ("This document discusses…")
   - Remove generic transitions ("Moreover", "Furthermore")
   - One claim per sentence; one idea per bullet
   - If two paragraphs say similar things, merge them

9. **Length discipline**
   - Count words; respect the cap
   - If the source genuinely needs more length, propose a deeper level rather than overflowing
   - If 80%+ of the source is redundant, say so in the summary

10. **Cite sparingly but visibly**
    - For multi-source summaries, attribute by `[Source A]` or footnote
    - For single-source summaries, no inline citations — but flag if any claim depends on a footnote in the source

## Pattern by source type

**Long report → executive summary**
- Headline: the report's bottom line in one sentence
- 3–5 key findings as bullets, each a claim
- Top 2–3 recommendations
- Critical caveats

**Meeting transcript → recap**
- Who attended (if not obvious)
- Decisions made
- Action items (owner, task, due date)
- Open questions
- Next meeting / next step
- *Don't paraphrase the discussion blow-by-blow — that's the transcript*

**Email thread → digest**
- Subject + thread length + participants
- What the thread is actually deciding/discussing
- Current position(s)
- Outstanding asks
- Optional: timeline of key messages

**Research paper → abstract-plus**
- Question and motivation
- Method (one line)
- Result (with effect size)
- Caveats / limitations
- Why it matters

**Long Slack/chat → digest**
- Topic clusters
- Decisions made
- Open questions
- People to follow up with

## Output contract

```json
{
  "depth": "executive",
  "audience": "exec",
  "word_count": 487,
  "one_line": "...",
  "summary_markdown": "...",
  "key_facts": ["..."],
  "decisions": ["..."],
  "action_items": [{"owner": "...", "task": "...", "due": "..."}],
  "quotes": [{"text": "...", "speaker": "...", "context": "..."}],
  "open_questions": ["..."],
  "sources": [{"id": "A", "title": "...", "type": "pdf"}],
  "warnings": ["section 4 of source had OCR errors; treat numbers with caution"]
}
```

## Edge cases & failure modes

- **Multi-source contradictions** — surface explicitly: "Source A says X; Source B says Y"
- **Speculation in source** — preserve hedges ("the team believes", "preliminary data suggests"); don't promote to fact
- **Confidential / PII content** — apply same classification to the summary; redact accordingly
- **Source is biased / one-sided** — the summary inherits that bias unless user asks for balance; flag it
- **Numbers don't reconcile in source** — note the discrepancy; don't pick one silently
- **Translations** — summarize in target language; keep proper nouns in original script with transliteration
- **Very long source (>200 pages)** — chunk-then-merge: per-chapter mini-summaries → cross-chunk reconciliation → final summary
- **Bullet-only sources (e.g. raw notes)** — preserve structure if useful; otherwise prose summary
- **Time-sensitive material** — anchor relative dates to absolute ("next quarter" → "Q3 2026")

## Related skills

- [[read-pdf]] / [[read-docx]] / [[read-xlsx]] / [[read-pptx]] / [[read-email]] / [[read-webpage]] / [[read-audio]] / [[read-video]] — to ingest source material
- [[write-memo]] — when the summary needs to drive a decision (not just inform)
- [[write-report]] — when full analysis is needed, not compression
- [[write-meeting-notes]] — for the specific case of meeting recaps
