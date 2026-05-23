---
name: style_transformer
description: Rewrite content in a different tone or for a different audience — formal ↔ casual, technical ↔ executive, internal ↔ external, dry ↔ persuasive, verbose ↔ direct, marketing-speak ↔ honest. Preserves meaning; changes register, framing, and voice. Use when content is correct but doesn't land for its reader.
---

# transform-style

Rewrite text in a different tone, voice, register, or persona — without changing what it says. Different from [[translate-jargon]] (changes terminology) and [[transform-length]] (changes size). This skill changes how it sounds.

## When to use

Invoke this skill when:
- An internal email needs to be customer-safe
- A formal report section needs to become a conversational blog post
- A technical update needs an executive version
- Marketing copy is hyperbolic and needs honest, direct framing (or vice versa)
- Drafted content sounds wrong for the reader (too stiff, too casual, too jargony, too vague)
- Multiple variants of the same message are needed for different audiences

## Inputs

- **text** (required)
- **target_tone** (required): pick from below or describe
  - `formal`, `professional`, `conversational`, `friendly`, `warm`
  - `direct`, `assertive`, `urgent`, `cautious`, `diplomatic`
  - `inspirational`, `persuasive`, `instructional`, `analytical`
  - `honest_no_buzzwords`, `marketing_polished`
  - Custom: "like an internal Slack message", "like a Senate hearing opening"
- **target_audience** (required): exec, customer, regulator, candidate, internal team, general public
- **persona** (optional): write as a specific role (CEO, support engineer, product manager, professor)
- **must_preserve** (optional): facts, numbers, named people, commitments
- **must_avoid** (optional): jargon list, banned words, certain framings
- **length_change** (optional): `same`, `tighter`, `expanded` (or chain to [[transform-length]])
- **output_format** (optional): `markdown` (default), side-by-side compare, variants for multiple audiences

## Style dimensions

| Dimension | Range |
|---|---|
| Formality | Very informal → casual → neutral → formal → ceremonial |
| Distance | Intimate → friendly → professional → arms-length → impersonal |
| Energy | Calm → measured → animated → urgent |
| Confidence | Hedged → cautious → balanced → confident → assertive |
| Concreteness | Abstract → balanced → concrete → vivid |
| Directness | Diplomatic → measured → direct → blunt |
| Brand voice | Generic → industry-standard → distinctive |

## Workflow

1. **Read the source for meaning** — extract the load-bearing facts, claims, commitments, asks
2. **Identify the target persona/audience** — what does this reader already know? What do they care about? What language do they use?
3. **Pick the dimension shifts** — formal-up? Direct-up? Hedge-down? Concrete-up?
4. **Rewrite, anchored on the facts**:
   - Substitute formal/informal lexicon as needed
   - Change sentence shapes (long+subordinate → short+direct, or vice versa)
   - Reframe through audience priorities (exec: impact; engineer: mechanism; customer: outcome)
   - Adjust hedging level (avoid certainty when source hedged; avoid hedge when source was assertive)
5. **Voice consistency** — first-person plural vs singular, present vs past, narrative POV consistent
6. **Preserve facts and commitments verbatim** — numbers, dates, names, promises
7. **Strip / add buzzwords** per target_tone
8. **Read-aloud test** — does it sound like the persona/audience? Could the source author have said this?
9. **Diff check** — what's lost, what's added; surface to user if material

## Common transformations

| From | To | Move |
|---|---|---|
| Marketing copy | Honest direct | Strip superlatives; replace abstractions with specifics; convert claims to evidence |
| Engineer update | Exec version | Lead with impact; drop mechanism; quantify; cut acronyms |
| Internal Slack | Customer email | Add greeting/sign-off; remove internal context; clarify acronyms; soften urgency markers |
| Cold pitch | Warm follow-up | Drop pitch-y language; reference prior context; reduce ask |
| Defensive | Accountable | Active voice; "I/we" ownership; specific commitments; drop "we believe" |
| Hedged research | Confident exec memo | Convert hedges to confidence levels; lead with conclusions; show the asks |
| Corporate-speak | Plain English | Replace `leverage / synergy / robust / best-in-class`; restructure passive into active |
| Apologetic | Professional confident | Strip "Sorry to bother", "Just wanted to", "I was hoping"; lead with the ask |

## Output contract

```json
{
  "source_tone": "marketing_polished",
  "target_tone": "honest_no_buzzwords",
  "audience": "Procurement evaluator",
  "rewrite": "...",
  "preserved_facts": ["12% improvement", "$1.4M investment", "by Q3 2026"],
  "changed": ["dropped 'industry-leading'", "replaced 'leverage' with 'use'", "converted 3 passive sentences to active"],
  "warnings": []
}
```

## Edge cases & failure modes

- **Legal / regulated content** — never rewrite into "plainer" language if the source's precision matters; flag and propose a separate plain-language summary alongside
- **Quotes from real people** — never paraphrase quotes; only attribution can change
- **Brand voice guidelines** — if user provides voice guide, treat as constraint
- **Apology language for incidents** — accountable tone is a feature, not a bug; do not minimize
- **Cross-cultural tone defaults** — what reads "warm" in US reads forward in JP/DE; consider locale
- **Persuasive content with manipulative defaults** — refuse to amplify pressure / scarcity / false urgency; honest persuasion only
- **Identity-laden voice imitation** — refuse to write "in the style of" a specific living individual in a way that could mislead; OK to write "in the style of" generic personas (CEO, professor)
- **Stripping necessary hedges** — when the source hedges because the data hedges, don't make the rewrite more confident than the evidence
- **Sentiment manipulation** — for customer-facing comms, do not paint a negative event positively; honest framing only

## Disclaimers

- Style rewrite preserves stated meaning; review for unintentional drift
- For external-facing / legal / regulated communication, human review required
- AI-generated rewrites may smooth out distinctive voice — keep originals where voice matters

## Related skills

- [[translate-jargon]] — when terminology also needs to change
- [[transform-length]] — when also resizing
- [[write-email]] / [[write-memo]] / [[write-press-release]] — when starting from scratch instead of rewriting
- [[audit-bias]] — to scan for biased language in source or rewrite
