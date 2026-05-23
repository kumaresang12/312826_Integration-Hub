---
name: pricing_comparator
description: Pricing teardowns across competitors — list price, effective price, packaging, tiers, discount patterns, hidden costs, TCO at multiple usage scenarios. Use for competitive pricing intelligence, deal benchmarking, packaging design, and price-positioning decisions. Distinct from [[compare-vendors]] (full vendor eval); this skill drills into pricing.
---

# compare-pricing

Tear apart how a set of competitors price the same category. Surface list vs. effective pricing, packaging mechanics, hidden costs, and total cost of ownership at the user's expected usage profile. Designed for pricing strategy, deal-team benchmarking, and customer-facing TCO comparisons.

## When to use

Invoke this skill when:
- Pricing strategy needs competitive benchmarking
- A deal team needs to anchor pricing in a competitive context
- A buyer needs to compare effective costs across vendors at a specific usage profile
- Packaging design needs an audit of how peers tier and gate features
- A win-loss postmortem points at pricing as the issue

For full vendor evaluation use [[compare-vendors]]; for competitor teardown more broadly use [[research-competitor]].

## Inputs

- **competitors** (required): 2–8 named offerings
- **category** (required): what's being priced (CDP, observability, payroll, etc.)
- **usage_profile** (optional): expected units (seats, events, GB, transactions, users)
- **buyer_segment** (optional): SMB / mid-market / enterprise (affects discount norms)
- **horizon** (optional): 1-year / 3-year (TCO)
- **geography** (optional): pricing varies by region
- **own_pricing** (optional): when used for self-positioning, include user's own
- **output_format** (optional): `markdown` (default), `xlsx`, `json`

## Extraction targets

1. **List pricing** — public price (where available), per unit, per tier, snapshot date
2. **Tiers / editions** — Free / Pro / Team / Enterprise; per-tier capabilities and limits
3. **Pricing model** — per-seat, per-event, per-GB, per-transaction, flat, tiered, freemium, consumption, hybrid
4. **Unit economics** — what the unit is (and how "unit" is defined varies — "active user" can mean very different things)
5. **Discount norms** — typical procurement discounts, volume tiers, multi-year discounts (from G2 reviews, channel partners, sales-leak signals)
6. **Hidden costs**:
   - Implementation / onboarding fees
   - SSO / SAML (often premium tier)
   - Audit logs
   - Data residency / dedicated tenant
   - Premium support tiers
   - API rate-limit upgrades
   - Storage / retention overage
   - Export / data egress
   - Per-environment (prod / staging / dev)
   - Customizations / professional services
7. **Commercial terms** — annual prepay discount, multi-year discount, ramp deals, payment terms, auto-renewal
8. **Free / trial / OSS** — free tier limits, trial period, open-source alternative
9. **Gating mechanics** — what each tier locks (often: SSO, RBAC, audit, residency, SLAs, dedicated support)
10. **Effective pricing at usage profile** — list × discount + add-ons + hidden costs, at the user's projected usage
11. **TCO** — multi-year total including growth assumption (usage typically grows 30–80% YoY in SaaS)
12. **Pricing evolution** — changes over the past 24 months (Wayback Machine on pricing page)

## Workflow

1. **Define the usage profile precisely**
   - Per pricing dimension, projected current value AND year-over-year growth
   - Be specific: "2,000 seats today growing to 3,500 in year 3"
   - Without a usage profile, comparisons are abstract and misleading

2. **Pull list pricing**
   - From public pricing page (snapshot dated)
   - For "Contact us" tiers, infer from review sites, G2, Gartner Peer Insights, customer mentions on Reddit, prior sales-disclosed deals
   - Capture the URL + date for each

3. **Map units to a common basis**
   - One vendor's "user" may be another's "seat" may be another's "MAU"
   - One vendor's "event" may include reads where another counts only writes
   - Normalize before comparing; document the mapping

4. **Walk each tier**
   - What's included
   - What's gated (and into which higher tier)
   - Hard limits (overage policies)

5. **Discount research**
   - G2 reviews mention pricing tells ("we negotiated 30% off list")
   - Channel partners publish discount bands
   - Annual contracts typically 10–20% below monthly
   - Multi-year typically additional 5–15%
   - Enterprise segment commonly gets 20–40% off list with negotiation

6. **Hidden cost inventory**
   - For each vendor, list every line item that wasn't on the headline pricing page
   - SSO often the largest hidden cost in B2B SaaS (forced upgrade to Enterprise tier)

7. **Compute effective price at user's profile**
   - List × (1 − discount_assumption) + add-ons + hidden costs + growth allowance
   - Show "low case" and "expected" — never single-point estimate

8. **TCO over horizon**
   - Apply usage growth model
   - Apply expected price escalations (typically 5–10% annual unless contractually capped)
   - Include switching costs (one-time implementation + integration)

9. **Packaging insights** (when purpose is packaging design)
   - Which features are universally gated vs. universally free
   - Which features anchor each tier
   - Which tiers seem under- or over-priced for what they include
   - Where pricing dimensions create friction (per-seat scales poorly; consumption creates billing anxiety)

10. **Positioning insights** (when purpose is competitive)
    - Cheapest at small scale vs. at large scale (these often differ)
    - Best value per X
    - Highest TCO and why
    - Where someone wins or loses on price

## Output contract

```json
{
  "category": "Customer data platform (mid-market)",
  "usage_profile": {"events_per_month_m": 25, "users": 50, "year_growth_pct": 40},
  "horizon": "3yr",
  "vendors": [
    {
      "name": "Acme",
      "list_pricing_snapshot": {"url": "https://acme.com/pricing", "date": "2026-05-20"},
      "model": "per-event with seat add-on",
      "tiers": [
        {"name": "Starter", "monthly": 800, "events_included_m": 5, "seats_included": 10, "gated": ["SSO", "RBAC", "audit logs"]},
        {"name": "Growth", "monthly": 2400, "events_included_m": 25, "seats_included": 25, "gated": ["dedicated tenant", "DPA premium"]},
        {"name": "Enterprise", "monthly": "custom", "events_included_m": "custom", "gated": []}
      ],
      "hidden_costs": [
        {"item": "SSO premium add-on (Starter/Growth)", "annual_usd": 6000},
        {"item": "Premium support", "annual_usd": 18000}
      ],
      "discount_norms": {"annual_prepay": 0.10, "3yr_commit": 0.20, "enterprise_neg": "20-35% off list"},
      "effective_year1_at_profile_usd": {"low": 38400, "expected": 52000},
      "tco_3yr_usd": {"low": 132000, "expected": 175000},
      "notes": "Forced upgrade to Enterprise typical when SSO required + dedicated tenant"
    },
    {"name": "Beta", "...": "..."}
  ],
  "comparison_matrix": [
    {"vendor": "Acme", "list_y1": 28800, "effective_expected_y1": 52000, "tco_3yr_expected": 175000},
    {"vendor": "Beta", "list_y1": 36000, "effective_expected_y1": 38000, "tco_3yr_expected": 138000}
  ],
  "insights": [
    "Acme cheapest at list but expensive at scale due to per-event pricing + growth",
    "Beta higher list but flat scaling; cheaper at 3yr TCO for this profile",
    "SSO is hidden cost in 2 of 3 vendors; budget separately",
    "Gamma freemium attractive at start, but drops off cliff above 10M events/mo"
  ],
  "warnings": ["Discount assumptions are heuristic; verify with sales conversation"]
}
```

## Edge cases & failure modes

- **"Contact us" pricing** — common at enterprise; surface that comparison is partial
- **Unit definition mismatches** — biggest source of bad comparisons; document mappings clearly
- **Bundling games** — vendor pitches "everything included" but the comparable feature is also in competitor's base tier; check carefully
- **Promotional pricing** — first-year discounts that revert; check fine print
- **Usage-based pricing volatility** — a single bad week can spike bill; surface uncertainty bands
- **FX & regional pricing** — same vendor charges very different USD-equivalent in EU vs. APAC; specify region
- **Channel pricing** — reseller markups; insist on direct quote
- **Bundled with cloud marketplace** — AWS/Azure/GCP marketplace can shift commit dynamics
- **Pricing change risk** — vendors raise prices; multi-year commits hedge but lock-in
- **OSS / self-host alternative** — include as a comparator; flag operational cost
- **Customer-facing TCO sharing** — if used to share with customer, ensure factual basis and avoid disparaging language about competitors
- **Anti-competitive framing** — never claim competitor's price falsely; cite snapshot date

## Disclaimers

- Pricing is point-in-time; refresh quarterly
- Discounts are heuristic; actual depends on negotiation
- Hidden-cost inventory is best-effort; surface unknowns
- Not all comparisons translate to all buyers

## Related skills

- [[compare-vendors]] — for full vendor proposal evaluation
- [[research-competitor]] — for broader teardown beyond pricing
- [[analyze-feedback]] — to mine customer reviews for pricing tells
- [[read-webpage]] — to fetch pricing pages
- [[write-memo]] — for the pricing positioning recommendation
- [[write-presentation]] — for the pricing committee readout
