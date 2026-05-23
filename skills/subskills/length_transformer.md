---
name: length_transformer
description: Expand or compress content while preserving meaning — shorten a 20-page report to 2 pages, expand a 3-line brief into a full memo, fit content into a specific word/char limit, or fit a tweet thread. Different from [[write-summary]] (compression to insight) and [[transform-style]] (tone change) — this skill changes size while keeping intent and voice.
---

# transform-length

Make content longer or shorter without changing what it says, who it's for, or how it sounds. Different from a summary: a transformed-length version is still the original kind of document, just resized. A 200-word version of a memo is still a memo; a 1000-word version of a tweet thread is still that thread, expanded.

## When to use

Invoke this skill when:
- A doc is too long for its reader (cut to fit attention budget)
- A draft is too short to be persuasive (expand with evidence, examples, context)
- Content needs to fit a hard limit (LinkedIn 3000 chars, tweet 280, 1-pager, abstract 250 words)
- A talk needs to fit a time slot (compress for 15 min slot, expand for 45 min)
- An exec wants the "page 1 only" version

## Inputs

- **text** (required)
- **direction** (required): `compress` or `expand`
- **target_size** (required): word count / char count / page count / minute count
- **must_preserve** (optional): specific facts, commitments, named items
- **may_drop** (optional): sections expendable when compressing
- **expand_with** (optional, expand only): `examples`, `evidence`, `context`, `caveats`, `methodology`, `quotes`
- **preserve_voice** (default true): keep original tone/register/persona
- **output_format** (optional): `markdown` (default), original document format

## Compression strategies (in order)

1. **Cut redundancy** — same idea stated twice, fold once
2. **Cut filler** — throat-clearing, transitions, qualifiers that don't change meaning
3. **Tighten sentences** — one idea per sentence, active voice, concrete verbs
4. **Replace phrases with words** — "in order to" → "to"; "at this point in time" → "now"
5. **Cut adverbs** — "very", "really", "actually", "basically"
6. **Cut metadiscourse** — "This section will discuss…", "As mentioned above…"
7. **Bullets where prose was decorative**
8. **Drop optional sections** (per `may_drop`) — appendices, background, methodology
9. **Reframe** — when 3 paragraphs can become 1 with a sharper claim
10. **Cut examples** — keep the strongest one
11. **Cut caveats** — keep the load-bearing ones; cut hedges that don't change conclusions

## Expansion strategies (in order, additive)

1. **Add the "so what"** — when source states a fact, add its implication
2. **Add concrete examples** — illustrate abstract claims
3. **Add evidence / sources** — back claims with data, citations, quotes
4. **Add context** — what came before, what's at stake, who's affected
5. **Add methodology** — how this was determined / measured
6. **Add caveats** — limits, assumptions, edge cases
7. **Add counterarguments** — what skeptics would say + response
8. **Add transitions** — connective tissue between claims
9. **Add scenarios** — "If X, then…; if Y, then…"
10. **Add visualizations** — figures, tables, diagrams (described)

**Never expand by**: padding, restating the same claim, adding adverbs/intensifiers, adding marketing fluff.

## Workflow

1. **Inventory the source** — list every load-bearing claim, fact, commitment, ask; mark expendable vs. essential
2. **Estimate compression/expansion factor** — 5:1 compression = aggressive (cut whole sections); 2:1 = tightening; 10:1 = summary territory (chain to [[write-summary]])
3. **Pick strategies appropriate to factor** — see above
4. **Rewrite, anchored on the inventory** — every essential claim must survive compression; every expansion addition must be substantive, not padding
5. **Voice check** — output should still sound like the source author/persona
6. **Length check** — count words/chars; iterate if over/under target
7. **Diff awareness** — surface what was dropped or added beyond original meaning

## Pattern shortcuts

| Original | Compressed |
|---|---|
| "It is important to note that…" | (drop) |
| "in order to" | "to" |
| "due to the fact that" | "because" |
| "at this point in time" | "now" |
| "a large number of" | "many" |
| "for the purpose of -ing" | "to -" |
| "in the event that" | "if" |
| "We are pleased to announce that" | "We're announcing" |

## Output contract

```json
{
  "direction": "compress",
  "source_words": 4820,
  "target_words": 800,
  "actual_words": 812,
  "ratio": "6:1",
  "rewrite": "...",
  "preserved": ["all 12 numeric claims", "all 4 commitments with dates", "all 3 named people"],
  "dropped": ["historical context (2 paragraphs)", "appendix methodology", "secondary example"],
  "warnings": ["3 caveats removed; user should verify they were not load-bearing"]
}
```

## Edge cases & failure modes

- **Hard limits (Twitter 280, executive summary 250 words)** — iterate to fit; if impossible without meaning loss, surface and propose alternative
- **Regulated content** — many disclosures have minimum-required content; never compress below mandated detail
- **Legal language** — never compress contract text; clauses cut may be load-bearing
- **Compression that crosses into summary** — at ~10:1 or more, this is [[write-summary]] not transform-length
- **Expansion into padding** — refuse; surface "source is already at the right size, expansion would dilute"
- **Voice drift** — expansion is most likely to introduce voice changes; preserve consistently
- **Numeric integrity** — every number must survive compression unchanged unless the user permits aggregation
- **Translation interaction** — compress then translate is safer than translate then compress (text lengths change cross-language)
- **Tables and figures** — counted differently per target; clarify "words" excludes tables vs. includes captions

## Disclaimers

- Lossy compression may remove nuance; review for high-stakes use
- Expanded content may dilute punchy originals; consider whether longer is actually better

## Related skills

- [[write-summary]] — when the goal is compression to insight, not just shortening
- [[transform-style]] — when also changing tone
- [[translate-jargon]] — when also changing terminology
- [[write-memo]] / [[write-report]] — when starting from scratch at the target length
