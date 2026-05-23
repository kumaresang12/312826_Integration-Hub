---
name: option_comparator
description: Decision matrix from a set of choices — products, strategies, designs, hires, locations, anything. User defines criteria + weights; this skill scores each option, surfaces trade-offs, and produces a defensible recommendation. Use for any "which of these should we pick" decision that benefits from structured comparison.
---

# compare-options

Build a decision matrix when the user has 2+ options and needs to choose. Generic across decision types: products, strategies, designs, candidates, locations, technical approaches. Different from [[compare-vendors]] (vendor proposals specifically) — this skill handles any structured choice.

## When to use

Invoke this skill when:
- The user is choosing between named alternatives ("A or B or C")
- A decision deserves structure but doesn't fit vendor/product categories (e.g. office locations, architectural approaches, marketing strategies, hire candidates)
- Multiple stakeholders need to vote / weigh in
- A decision will be audited or revisited; a record matters

## Inputs

- **decision** (required): the question — "Which X should we pick?"
- **options** (required): 2–8 named alternatives
- **criteria** (optional): if not given, propose a set based on the decision type
- **weights** (optional): per-criterion; default = equal weights
- **must_haves** (optional): pass/fail dimensions
- **stakeholders** (optional): for multi-voter scoring
- **constraints** (optional): budget, time, regulatory, etc.
- **output_format** (optional): `markdown` (default), `xlsx`, `slide`, `json`

## Workflow

1. **Frame the decision precisely**
   - One sentence: "Choose [X] for [purpose] given [constraints]"
   - Confirm: are we comparing alternatives at the same level (apples-to-apples)?
   - Confirm: is "do nothing" a valid option? Often is — add it explicitly.

2. **Propose criteria if not provided**
   - 4–8 criteria typically; more gets noisy
   - Mix of: fit (does it solve the problem), cost, risk, time, reversibility, strategic fit, second-order effects
   - Confirm criteria with user BEFORE scoring (avoids post-hoc bias)

3. **Set weights**
   - Sum to 100
   - Default equal weights if user has no view
   - For high-stakes decisions, lock weights before introducing options

4. **Define scoring rubric**
   - 1–5 scale (or 1–10) with anchored descriptions per point
   - Example: 1 = "Significantly worse than alternatives", 3 = "Acceptable", 5 = "Clearly best in class"
   - Avoid pure subjective scoring without rubric — leads to gaming

5. **Score each option × criterion**
   - Per cell: score + rationale + supporting evidence
   - Score must-haves first; eliminate options that fail any
   - Then score remaining options on weighted criteria

6. **Compute weighted scores**
   - Σ (weight × score) per option
   - Surface both raw and weighted views

7. **Sensitivity analysis (high-stakes)**
   - What if a weight changed by 10%? Does ranking flip?
   - If ranking is fragile, surface it (decision needs sharper criteria or a tie-breaker)

8. **Surface trade-offs**
   - For each option: what does it gain vs. lose?
   - "Pick A: better on X, worse on Y, neutral on Z"
   - Make trade-offs explicit, not hidden in scores

9. **Recommendation**
   - Top-scored option + rationale
   - Runner-up + when it would beat the recommendation
   - "Do nothing" comparison if relevant
   - Conditions / contingencies

10. **Document the decision**
    - Decision frame
    - Options considered (including ones rejected before scoring)
    - Criteria + weights + rationale for both
    - Scores + evidence
    - Trade-offs
    - Recommendation
    - Dissenting views (if any)
    - Reversibility note: how hard to change later

## Common criterion sets by decision type

| Decision type | Default criteria |
|---|---|
| Product selection | Fit, TCO, risk, implementation effort, support, vendor viability |
| Strategy (build/buy/partner/wait) | Time, cost, risk, capability fit, strategic value, optionality |
| Architectural | Fit, complexity, scalability, cost (operational), reversibility, team familiarity |
| Hiring (between final candidates) | Capability, trajectory, culture add, scope alignment, comp fit, time-to-productivity |
| Location | Cost, talent access, time zone, language, regulatory, infrastructure, strategic |
| Branding / naming | Memorability, fit, legal availability, scalability, differentiation |
| Pricing / packaging | Revenue, conversion, retention, simplicity, competitive position |

## Output contract

```json
{
  "decision": "Which integration architecture for the data pipeline?",
  "options": ["Direct API", "Event bus (Kafka)", "ETL via Fivetran", "Custom CDC"],
  "must_haves": [
    {"name": "Sub-15min latency", "results": {"Direct API": "pass", "Event bus": "pass", "Fivetran": "fail", "Custom CDC": "pass"}}
  ],
  "options_after_must_have": ["Direct API", "Event bus", "Custom CDC"],
  "criteria": [
    {"name": "Implementation effort", "weight": 25},
    {"name": "Operational cost (3yr)", "weight": 20},
    {"name": "Scalability", "weight": 20},
    {"name": "Team familiarity", "weight": 15},
    {"name": "Reversibility", "weight": 10},
    {"name": "Vendor/dependency risk", "weight": 10}
  ],
  "scores": [
    {"option": "Direct API", "criteria": {"Implementation effort": 5, "...": "..."}, "weighted": 3.85, "rationale_per_criterion": {...}},
    {"option": "Event bus", "criteria": {...}, "weighted": 4.05},
    {"option": "Custom CDC", "criteria": {...}, "weighted": 3.20}
  ],
  "ranking": ["Event bus", "Direct API", "Custom CDC"],
  "sensitivity": "Top two within 0.20; if 'Team familiarity' weighted higher (>20), Direct API would lead",
  "trade_offs": {
    "Event bus": "Scales best; highest implementation effort; mid-tier reversibility",
    "Direct API": "Lowest effort; constrained at scale; easiest to undo"
  },
  "recommendation": "Event bus, with phased rollout (start with 2 producers/2 consumers) to manage implementation effort",
  "conditions": ["Hire one Kafka-experienced engineer before commit", "6-week spike to validate operational tooling"],
  "do_nothing_view": "Existing batch process meets needs for 6-9 months; decide between Event bus and Direct API by Q3 based on volume trajectory"
}
```

## Edge cases & failure modes

- **One option dominates** — if A scores better on every criterion, the matrix isn't really needed; surface that and recommend
- **Tied scores** — propose a tie-breaker criterion or surface the trade-off
- **Hidden weights** — user says "they're roughly equal" but mentions one repeatedly; surface and confirm
- **Post-hoc rationalization** — if scoring after a preference is formed, audit by asking what scores would change minds
- **Missing "do nothing"** — many decisions don't require action now; include status quo as an option
- **Options at different levels of detail** — re-scope to apples-to-apples before scoring
- **Single-criterion decisions** — matrix overkill; just answer directly
- **Decisions actually about identity / values** — matrices fight values-driven decisions; surface and recommend a different framing
- **Excessive precision** — 3.85 vs 3.80 isn't meaningful; round to one decimal
- **Strategic vs operational mixing** — separate strategic fit from execution feasibility scores; can mislead averages
- **Reversibility under-weighted** — for high-blast-radius decisions, reversibility deserves heavy weight; flag if absent

## Disclaimers

- Decision matrices structure analysis; they don't make decisions
- Weights and scores carry bias; have multiple reviewers
- Update criteria as new information emerges

## Related skills

- [[compare-vendors]] — for vendor proposal comparison specifically
- [[decide-buy-vs-build]] — for the canonical build/buy decision
- [[decide-prioritization]] — for ranking many items, not picking one of few
- [[write-memo]] — to document the decision and rationale
- [[write-presentation]] — for the steering committee review
