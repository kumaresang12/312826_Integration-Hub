---
name: memo_writer
description: Executive memos and briefing notes — short, decision-focused, BLUF-style documents for senior readers. Use when the user wants a 1–3 page memo: recommendation memo, briefing note, decision memo, policy memo, board update, or one-pager. Optimized for skim-then-decide reading.
---

# write-memo

Generate decision-grade memos: short, structured, opinionated. A memo exists to get a busy reader to a decision or shared understanding within ~5 minutes of reading. Different from [[write-report]] (analytical, archival) and [[write-summary]] (compression of existing material).

## When to use

Invoke this skill when:
- The user asks for a "memo", "briefing note", "one-pager", "decision memo", "policy memo", or "board note"
- The deliverable is 1–3 pages, intended for skim reading by a senior audience
- The goal is to inform a decision or align on a position, not to teach
- Audience expects BLUF and tight prose, not narrative buildup

For longer analytical work use [[write-report]]; for purely compressive output use [[write-summary]].

## Inputs

- **purpose** (required): the decision or question the memo addresses
- **audience** (required): named role(s) — CEO, board, regulator, country head, hiring committee, etc.
- **memo_type** (optional): `recommendation`, `decision`, `briefing`, `policy`, `info`, `board_update`
- **recommendation** (optional): if the user knows the answer, state it; if they want help reasoning to one, say so
- **inputs**: source files, data, prior decisions
- **length_target** (optional): default = 1 page (≈500 words), max = 3 pages
- **tone** (optional): `formal` (default), `direct`, `cautious` (for regulatory/legal)
- **output_format** (optional): `markdown` (default), `docx`, `pdf`

## Standard structure

A memo skeleton fits on one page. Adapt by type:

**Header**
```
TO:      <recipient(s) by name and title>
FROM:    <author + team>
DATE:    <YYYY-MM-DD>
SUBJECT: <one-line topic — verb-first when possible>
RE:      <decision being requested, if a decision memo>
CLASSIFICATION: <Public / Internal / Confidential / Privileged>
```

**Body (in order)**

1. **Bottom line / Recommendation** (2–3 sentences)
   - The decision asked for and the recommended answer
   - Or: the single most important thing the reader needs to know

2. **Background / Context** (1 short paragraph)
   - What's changed that makes this memo necessary
   - Prior decisions or commitments this builds on

3. **Key facts / Analysis** (3–5 bullets or numbered points)
   - The minimum facts needed to evaluate the recommendation
   - Each point should be a claim, not a topic

4. **Options considered** (decision memos only)
   - 2–4 options, each with one-line pros/cons
   - Mark the recommended option clearly

5. **Risks & mitigations** (3–5 bullets)
   - The things that could go wrong; how we'd respond

6. **Ask / Next steps**
   - Specific ask of the reader (approve / discuss / sign / no action needed)
   - Owner and date for next step

7. **Attachments** (if any) — listed by name; not summarized inline

Memo-type variants:
- **Recommendation memo**: lead with "We recommend X"
- **Decision memo**: lead with "We need a decision on X by [date]"
- **Briefing note**: lead with "Background for your meeting with Y"
- **Policy memo**: lead with the policy statement; follow with rationale
- **Board update**: lead with metrics vs plan, then narrative
- **Info memo**: lead with "For your awareness" — no ask

## Workflow

1. **Confirm the ask** — if "memo" is ambiguous, ask: decision needed? recommendation? FYI? deadline?

2. **Identify the bottom line first**
   - Write the recommendation/headline in one sentence before anything else
   - If you can't, the memo isn't ready to be written

3. **Triage the facts**
   - List everything the reader might want to know
   - Cut to the minimum that supports the recommendation
   - Move detail to a one-page appendix; never make the reader hunt

4. **Draft in inverted-pyramid order**
   - Most important first; supporting next; nuance last
   - A reader who stops after the first paragraph should still get the right takeaway

5. **Tight prose**
   - Active voice; one idea per sentence; one claim per bullet
   - No throat-clearing ("This memo will outline…")
   - No padding ("As you may be aware…")
   - Numbers always with units and time period

6. **Format for skim**
   - Bold the recommendation
   - Use short headings every ~150 words
   - Bullets > paragraphs for fact lists
   - Tables for options comparison

7. **Sanity check**
   - Could the reader make the decision from this memo alone?
   - Is every claim sourced or attributable?
   - Have you stated who needs to do what by when?

## Example skeletons

**Decision memo (one-page)**
```markdown
**TO:** Jane Doe, CEO
**FROM:** A. Patel, Head of Platform
**DATE:** 2026-05-21
**SUBJECT:** Approval to migrate billing to Vendor X — decision needed by 2026-05-30
**CLASSIFICATION:** Internal

**Recommendation.** Approve migration to Vendor X over a 6-month phased rollout. Total cost $1.4M; expected payback in 14 months via reduced support load.

**Background.** Our current billing stack has caused 4 of the last 6 P1 incidents and blocks our EU rollout (no SEPA). We evaluated three alternatives in Q1.

**Why Vendor X.**
- SEPA + ACH + cards in one stack; closes EU blocker
- Lower TCO than incumbents (–22% over 3yr)
- Reference customers in our segment with 2+ years in production

**Options considered.**

| Option | TCO 3yr | EU ready | Recommend |
|---|---|---|---|
| Vendor X | $4.1M | Yes | ✅ |
| Vendor Y | $5.2M | Yes |  |
| Stay + extend | $5.0M | No (build) |  |

**Risks.** Migration cutover risk (mitigated by parallel run); vendor lock-in (mitigated by exportable schema commitment in MSA).

**Ask.** Approve migration plan; finance to release $400K for Phase 1 by Jun 15.
```

## Output contract

```json
{
  "to": ["Jane Doe, CEO"],
  "from": "A. Patel, Head of Platform",
  "date": "2026-05-21",
  "subject": "...",
  "classification": "Internal",
  "bottom_line": "...",
  "background": "...",
  "key_points": ["...", "..."],
  "options": [{"name": "Vendor X", "tco": "$4.1M", "recommended": true}],
  "risks": ["..."],
  "ask": "...",
  "attachments": ["..."]
}
```

## Edge cases & failure modes

- **No clear ask** — push back on the user; a memo without an ask is an [[write-summary]] or [[write-report]]
- **Politically sensitive** — surface that legal/comms should review; do not soften facts but flag inferences as such
- **Confidential / privileged** — apply classification; warn about distribution
- **Long source material** — pre-summarize via [[write-summary]]; keep the memo at ≤1 page
- **Reader is hostile or skeptical** — front-load the strongest evidence; address the counter-argument explicitly
- **Multiple recipients with different needs** — write to the senior-most decider; offer addenda for others

## Related skills

- [[write-report]] — when 1 page isn't enough
- [[write-summary]] — to compress source material before drafting
- [[write-email]] — when the memo body is the email itself
- [[write-presentation]] — when the same content needs a deck version
