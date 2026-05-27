---
name: prioritization_advisor
description: Prioritize a backlog by configurable criteria — RICE, MoSCoW, weighted shortest job first (WSJF), impact/effort, ICE, or custom. Use for product roadmaps, project portfolios, work queues, support backlogs. Produces a ranked list with rationale and surfaces the trade-offs of the chosen criteria.
---

# decide-prioritization

Rank a list of items against configurable criteria. Different from [[compare-options]] (picking one of few alternatives): this skill orders many items (10s to 100s) where the user typically does the top N and defers the rest.

## When to use

Invoke this skill when:
- A product backlog needs roadmap ranking
- A project portfolio needs annual planning ranking
- A bug list needs triage
- Many features compete for a fixed engineering quarter
- Customer requests need a defensible "yes / not now / no" answer
- A migration / cleanup backlog needs sequencing

## Inputs

- **items** (required): list with descriptions; ideally with estimates (effort, value)
- **framework** (optional): `RICE`, `ICE`, `WSJF`, `moscow`, `impact_effort`, `custom`
- **weights** (optional): custom weights per dimension
- **constraints**: capacity (engineers × weeks), deadline, must-do items, dependencies
- **strategic_filter** (optional): map items to OKRs or themes
- **output_format** (optional): `markdown` (default), `xlsx`, `notion`, `json`

## Frameworks

### RICE
`Score = (Reach × Impact × Confidence) / Effort`
- **Reach**: # of users / events / customers affected per period
- **Impact**: 0.25 (minimal) / 0.5 / 1 (medium) / 2 / 3 (massive)
- **Confidence**: 0.5 (low) / 0.8 / 1.0 (high) — multiplier penalty for guesses
- **Effort**: person-weeks
- Best for: product roadmaps with comparable items

### ICE
`Score = Impact × Confidence × Ease`
- Each 1–10
- Faster than RICE; less rigorous
- Best for: quick triage; growth experiments

### WSJF (SAFe)
`Score = Cost of Delay / Job Size`
- **Cost of Delay** = User/Business Value + Time Criticality + Risk Reduction/Opportunity Enablement
- Each scored Fibonacci (1, 2, 3, 5, 8, 13, 21)
- Best for: portfolio-level prioritization with delay sensitivity

### MoSCoW
- **Must / Should / Could / Won't (this period)**
- Categorical, not numeric
- Best for: scope negotiation on a fixed time-box (release planning)

### Impact / Effort (2x2)
- High impact / Low effort = do first (quick wins)
- High / High = strategic; plan carefully
- Low / Low = fillers
- Low impact / High effort = decline
- Best for: simple gut-check sort

### Kano model (for product features)
- Basic / Performance / Excitement / Indifferent / Reverse
- Best for: feature prioritization driven by customer satisfaction

## Workflow

1. **Confirm the goal** — what does "top of the list" mean? Most user value? Lowest risk? Quickest win? Most strategic?
2. **Pick the framework** — match to decision type and information available
3. **Normalize items** — same level of granularity; break up giant items into smaller; merge near-duplicates
4. **Score consistently**
   - Same scorer (or calibrated multi-scorers) across items
   - Score against rubric, not memory
   - For confidence, distinguish "we know" vs "we think"
5. **Compute & rank** — apply the framework
6. **Apply hard constraints**
   - Must-do items (legal, compliance, security) — top regardless of score
   - Dependencies — predecessors must come first
   - Capacity — line below capacity = "this period"; above = "next"
7. **Surface trade-offs**
   - "Here's what happens if you do top 10": coverage of OKRs, customer themes, technical debt vs new feature mix
   - Anti-portfolio: items that don't make the cut, in case sponsor disagrees
8. **Sensitivity check** — what if Effort estimates are 50% off? Does ranking change materially?
9. **Sanity check**
   - Top 10 includes adequate strategic-theme coverage?
   - Quick wins included (morale)?
   - Risk items / compliance addressed?
   - Tech debt allocated (or rolling forward)?
10. **Output the ranked list with rationale per item, and the "line"** — what's in, what's out, what's borderline

## Common biases to surface

- **Recency bias** — recently mentioned items inflate
- **Squeaky-wheel bias** — items with loud advocates rise
- **Hammer/nail bias** — items aligned with current capability win
- **HiPPO** (Highest Paid Person's Opinion) — leader's pet projects
- **Sunk cost** — already started ≠ should continue
- **Pattern**: when bias suspected, run a scoring exercise without revealing who proposed the item

## Output contract

```json
{
  "framework": "RICE",
  "scoring_period": "2026 Q3 (12 weeks, 6 engineers)",
  "capacity_person_weeks": 72,
  "items": [
    {
      "id": "P-101",
      "title": "Reduce dashboard load time",
      "reach_per_qtr": 8400,
      "impact": 2,
      "confidence": 0.8,
      "effort_pw": 4,
      "rice_score": 3360,
      "rank": 1,
      "rationale": "Top customer complaint; high reach; confident in solution path",
      "themes": ["Reliability", "Customer satisfaction"],
      "below_line": false
    }
  ],
  "must_do_items": ["GDPR breach notification update (compliance)", "SOC 2 evidence collection (audit)"],
  "in_this_period": ["P-101", "P-115", "P-203", "P-088", "P-301", "P-417"],
  "below_line": ["P-902", "P-621", "..."],
  "trade_offs": "Top 6 cover 3 of 4 strategic themes; no progress on 'developer productivity' theme this quarter — flagged",
  "sensitivity": "If P-115's effort estimate is 50% higher (12pw vs 8), it drops below line; backup P-118 ready",
  "biases_surfaced": ["Sales-org items disproportionately ranked high — consider why"],
  "review_cadence": "Mid-quarter re-prioritization at week 6"
}
```

## Edge cases & failure modes

- **Tiny items inflating rank** — small effort + small impact can score high in RICE; impose minimum item size
- **Whale items** — single huge item ranks low per item but is strategically critical; tag separately
- **Bundled vs unbundled** — same work scored as one item vs many gives different ranking; force consistent granularity
- **Estimates that are guesses** — confidence should reflect; use ranges (`p50 / p90`) for high-uncertainty items
- **OKR misalignment** — top-ranked items may not advance objectives; add strategic-fit weight
- **Dependency conflicts** — high-scored item depends on low-scored item; either elevate prereq or surface
- **Politically charged items** — when item proposer matters more than item: anonymize during scoring
- **Compliance items** — should NEVER lose to a feature; gate as must-do
- **Stretch goals** — keep a few "if time permits" items below the line, ready to pull up
- **Re-ranking too often** — kills flow; re-prioritize at clear cadence boundaries
- **Never-finished items** — items below the line for 3+ quarters: kill or escalate; don't let them rot

## Disclaimers

- Frameworks structure thinking; they don't substitute for judgment
- Scoring is point-in-time; refresh at planning boundaries
- Document why the team did NOT do something — useful for the next planning round

## Related skills

- [[compare-options]] — when picking one of few alternatives, not ranking many
- [[decide-risk]] — for the must-do compliance/risk items
- [[plan-project]] — for executing the top-ranked items
- [[analyze-feedback]] — to inform item value from customer voice
- [[communicate-stakeholder]] — for explaining priorities to leadership
