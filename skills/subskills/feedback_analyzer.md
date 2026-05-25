---
name: feedback_analyzer
description: Cluster customer feedback into themes — from support tickets, app reviews, NPS verbatims, sales-loss notes, social mentions, in-product feedback widgets, community posts. Produces a prioritized theme tree with frequency, severity, sentiment, drivers, and quotable examples. Different from [[analyze-survey]] (formal surveys) — this is for continuous, multi-channel signal.
---

# analyze-feedback

Synthesize customer feedback from any channel into a structured, prioritized theme tree. Designed for product, support, success, and CX teams who need to turn high-volume, noisy signal into a small number of decisions.

## When to use

Invoke this skill when:
- The user has feedback from one or more sources: support tickets, app store reviews, social mentions (Twitter/X, Reddit, LinkedIn), in-product widgets (Pendo, Productboard), community posts, sales-loss / churn notes, customer call notes (chain from [[read-audio]]), CSM QBR notes
- The user wants to know "what are customers saying about X?" or "what should we build next?"
- A continuous feedback loop needs synthesis into a weekly/monthly digest
- A product / support / success leader needs a prioritized action list

For one-time formal surveys with structured open-ended questions, use [[analyze-survey]] instead.

## Inputs

- **feedback** (required): one or more sources; ideally a unified table with `source`, `date`, `customer_id`, `text`, `rating` (optional), `tags` (optional)
- **product_or_area** (optional): scope the analysis (entire product / a feature / a journey)
- **mode** (optional): `themes` (default), `roadmap_input`, `churn_drivers`, `feature_requests`, `bugs`, `competitor_mentions`, `quotes`, `full`
- **time_range** (optional): date range to scope; default = all
- **segment_attributes** (optional): tier (free/pro/enterprise), region, lifecycle stage, ARR — for cross-cuts
- **prior_taxonomy** (optional): existing theme tree to code against (preserves continuity across periods)
- **output_format** (optional): `markdown` (default), `xlsx`, `json`, `notion_table`

## Extraction targets

1. **Theme tree** — hierarchical: top-level categories → themes → sub-themes
2. **Frequency** — count and % per theme; across sources and total
3. **Severity** — impact when mentioned (workflow blocker / annoyance / nice-to-have)
4. **Sentiment** — net per theme
5. **Trend** — increasing / stable / decreasing vs prior period
6. **Source mix** — which channels surface this theme (support-heavy vs. review-heavy)
7. **Segment skew** — which customer segments are mentioning it
8. **Linked tickets / IDs** — every theme should be traceable back to source records
9. **Representative quotes** — anonymized, vivid
10. **Feature requests vs. bug reports vs. UX friction vs. content/messaging** — different downstream owners
11. **Competitor mentions** — what they're being compared to
12. **Churn / cancellation signals** — explicit and implicit
13. **NPS / CSAT impact** — when scores are present, correlate

## Workflow

1. **Unify the data**
   - Normalize columns across sources: source, date, customer_id, segment, text, rating, status, link
   - De-duplicate where the same customer submitted via multiple channels
   - For threaded conversations (tickets, community posts), use the first customer message as primary; treat agent replies as context only

2. **Source-specific preprocessing**
   - **Support tickets**: strip auto-replies, signatures, internal notes; weight by ticket volume per customer (one customer with 30 tickets shouldn't dominate)
   - **App store reviews**: keep star rating; preserve language; flag astroturfing patterns (template text)
   - **Social posts**: identify reply chains; strip @-mentions and hashtags from sentiment scoring
   - **Sales-loss notes**: rich but biased toward what reps capture; weight cautiously
   - **NPS verbatims**: tie each verbatim to its numeric score
   - **CSM notes**: often summarized already; preserve summary structure

3. **Initial scan + theme draft**
   - Skim 30–50 items per source to understand vocabulary
   - Draft top-level categories (e.g. Performance, UX, Pricing, Integrations, Onboarding, Reliability, Support quality, Feature requests, Documentation, Trust & safety)
   - Within each, allow themes to emerge bottom-up

4. **Code at scale**
   - Multi-label: one feedback item often touches multiple themes
   - For each (item, theme), capture: sentiment, severity, request-type (bug/feature/ux/policy)
   - Track item IDs so themes link back to evidence

5. **Distinguish request types** (drives downstream routing)
   - **Bug**: something broken that should work
   - **Feature request**: net-new capability
   - **UX friction**: existing feature works but is hard to use
   - **Performance**: speed, reliability, scale
   - **Pricing / packaging**: value perception, tier disagreement
   - **Trust / safety**: data, privacy, moderation
   - **Documentation / education**: capability exists but not discoverable
   - **Support quality**: process / responsiveness / resolution
   - **Competitor comparison**: gap relative to alternative

6. **Severity scoring**
   - Workflow blocker: customer can't complete a critical path
   - Major friction: causes workarounds, time loss, escalation
   - Annoyance: noticeable but tolerable
   - Nice-to-have: would prefer but no impact
   - Calibrate from language: "can't", "stuck", "lost data" = blocker; "wish", "would be nice" = enhancement

7. **Frequency × severity × segment value**
   - Raw counts mislead — a paid enterprise blocker mentioned by 3 customers may outrank a free-tier annoyance mentioned by 50
   - Weight: frequency × severity × segment ARR (where data permits) → priority score
   - Surface both raw and weighted views

8. **Trend & change detection (with prior period)**
   - Themes new this period (didn't exist or below threshold prior)
   - Themes growing (frequency up X%)
   - Themes resolved (frequency down after a release — validate cause)
   - Spike detection: themes that spiked in a narrow window (often tied to a release or outage)

9. **Cross-cuts**
   - By segment (tier, region, vertical)
   - By lifecycle stage (trial, new, mature, at-risk)
   - By acquisition source

10. **Risk-flag pass**
    - Privacy / security complaints
    - Accessibility issues
    - Regulatory / compliance concerns
    - Discrimination / harassment in product behavior
    - Public-relations risk language (will tweet, will tell press, lawsuit)
    - Surface to the right team via the escalation policy

11. **Roadmap synthesis (mode=`roadmap_input`)**
    - Group themes into candidate roadmap items
    - For each: problem statement, evidence count, severity, recommended size (S/M/L), confidence
    - Identify quick wins vs. strategic bets vs. defer / decline

12. **Output**
    - Executive headline
    - Top themes table (frequency × severity × trend × source)
    - Roadmap recommendations
    - Quotable examples
    - Spike alerts / risk flags
    - Methodology + sample sizes + caveats

## Theme tree template (illustrative)

```
Reliability
├── Outages / downtime
├── Slow load times — dashboard
├── Slow load times — search
└── Sync delays

Onboarding
├── Initial setup confusion
├── Invite flow friction
└── First-value time too long

Integrations
├── Salesforce — bidirectional sync gaps
├── Slack — message formatting
└── Missing: Hubspot

Pricing & packaging
├── Free tier limits hit too soon
├── Pro tier vs Team tier confusion
└── Annual discount unclear

Trust & data
├── Export limitations
├── Data residency requests (EU)
└── SSO required on lower tiers

Support experience
├── Slow first response
└── Repeated context-gathering across reps
```

## Output contract

```json
{
  "scope": {"product": "...", "time_range": "2026-03-01..2026-05-21", "sources": ["zendesk", "intercom", "app_store_reviews", "twitter"], "n_items": 4827},
  "executive_summary": "...",
  "themes": [
    {
      "id": "T-12",
      "path": "Reliability > Slow load times - dashboard",
      "frequency": 312,
      "frequency_pct": 6.5,
      "severity_mix": {"blocker": 41, "major": 187, "annoyance": 84},
      "sentiment": {"positive": 2, "neutral": 38, "negative": 272},
      "trend_vs_prior": "+47%",
      "source_mix": {"support": 198, "reviews": 76, "twitter": 38},
      "segment_skew": "Enterprise customers 3.2x more affected",
      "evidence_ids": ["TICKET-44812", "REVIEW-9912", "..."],
      "representative_quotes": [
        {"text": "Dashboard takes 30+ seconds to load when filtering by team — unusable in QBRs.", "source": "support", "tier": "Enterprise"}
      ],
      "request_type": "performance",
      "owner_suggestion": "Platform"
    }
  ],
  "trend_alerts": [{"theme_id": "T-12", "change": "+47%", "likely_cause": "Coincides with March 2026 dashboard release"}],
  "risk_flags": [],
  "roadmap_recommendations": [
    {"title": "Investigate dashboard load-time regression", "evidence_themes": ["T-12"], "priority": "P0", "size": "M"}
  ],
  "methodology": {
    "coding": "Hybrid: deductive against prior taxonomy, inductive for new themes",
    "sample_strategy": "Full population for support; rate-limited sample for social",
    "calibration": "10% double-coded; inter-coder agreement 0.81"
  },
  "warnings": ["Twitter sample limited by API quota — directional only"]
}
```

## Edge cases & failure modes

- **Volume-skewed sources** — one noisy social account or a templated review-bombing campaign can distort; cap per-author contribution
- **Survivor bias** — feedback comes disproportionately from engaged users; churned users are silent. Pair with churn-driver analysis where possible.
- **Translation** — multi-language feedback common; translate but preserve original; check for idioms
- **Sarcasm & irony** — common in reviews; calibrate sentiment
- **AI-generated reviews / posts** — fake-review patterns (templated language, low specificity); flag and exclude with note
- **Privacy** — feedback may include PII (other customers, internal employees, account IDs); redact aggressively in any shared output
- **Small N in a segment** — don't draw conclusions from <5 mentions in a segment
- **Crisis / incident windows** — exclude or analyze separately; otherwise one incident dominates the period
- **Trending vs. surging** — distinguish gradual growth from spikes; spikes often have a single cause
- **Themes drifting across periods** — preserve theme IDs across periods even if labels evolve, to keep trend lines comparable
- **Conflating bug vs feature request** — common error; "I wish X did Y" might be a feature OR a bug depending on whether the documented behavior is Y

## Disclaimers

- Qualitative synthesis is interpretive; alternative groupings are possible
- Volume ≠ priority; weighted by severity and segment value
- AI-generated themes should be reviewed by someone close to the product
- Risk-flagged items need direct escalation, not aggregated reporting

## Related skills

- [[analyze-survey]] — for formal surveys with defined questions and populations
- [[analyze-meeting]] — for customer calls / interviews that need themed across many calls
- [[read-audio]] / [[read-video]] — to ingest customer call recordings
- [[read-email]] — for email-based feedback channels
- [[read-webpage]] — for forum / community / review-site scraping
- [[write-report]] — for monthly / quarterly customer-voice report
- [[write-presentation]] — for product / leadership readouts
- [[write-summary]] — for weekly digest
