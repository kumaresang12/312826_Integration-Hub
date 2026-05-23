---
name: vendor_comparator
description: Side-by-side analysis of vendor proposals — capabilities, pricing, terms, references, risk, fit. Produces a structured comparison matrix with weighted scoring, gap analysis, and a recommendation. Use after [[analyze-rfp]] when proposals come in, or for ad-hoc vendor evaluation outside RFP processes.
---

# compare-vendors

Compare 2–8 vendor proposals or offerings against a set of evaluation criteria. Produces a scoring matrix, gap analysis per vendor, total cost-of-ownership view, risk register, and a defensible recommendation.

## When to use

Invoke this skill when:
- Multiple vendor proposals (post-RFP) need head-to-head evaluation
- A buyer is choosing between 2–4 known products without a formal RFP
- A renewal decision needs incumbents vs alternatives
- Procurement needs a defensible selection record for audit

For competitive intelligence on a single competitor use [[research-competitor]]; for the RFP itself use [[analyze-rfp]].

## Inputs

- **vendors** (required): 2–8 named vendors + their proposals/quotes/contracts
- **criteria** (required): evaluation dimensions with weights
- **must_haves** (optional): pass/fail criteria
- **commercial_terms** (optional): pricing structure, contract length, optionality
- **buyer_context**: org size, segment, geography, existing stack
- **output_format** (optional): `markdown` (default), `xlsx` (matrix), `presentation_outline`, `json`

## Standard evaluation dimensions

1. **Functional fit** — capabilities mapped to requirements
2. **Non-functional** — performance, scale, availability, security
3. **Compliance & certifications** — SOC 2, ISO, HIPAA, FedRAMP, regional
4. **Integration & ecosystem** — connectors, APIs, marketplace presence
5. **UX & adoption** — usability, training burden, change management
6. **Implementation** — time, complexity, professional services need
7. **Support & success** — coverage, SLAs, escalation, named CSM
8. **Pricing & TCO** — list, expected discount, ramp, year-2 and year-3 cost, hidden costs (overage, support tiers, data export)
9. **Contract terms** — auto-renewal, termination rights, IP, liability, data protection — chain to [[analyze-contract]]
10. **Vendor viability** — financial stability, momentum, public-co or VC-backed, runway
11. **References** — quality of customer references, peer use in segment
12. **Risk** — concentration, geopolitical exposure, change-of-control
13. **Roadmap alignment** — public roadmap fits buyer's direction

## Workflow

1. **Establish scoring framework**
   - Weight each criterion (sums to 100)
   - Per criterion, define scoring rubric (1–5 scale with anchors)
   - Distinguish must-haves (pass/fail) from scored criteria
   - Get sign-off on weights BEFORE seeing proposals (avoids post-hoc bias)

2. **Build the matrix**
   - Vendors as columns, criteria as rows
   - Score each cell with rationale + source (proposal page, demo, reference call)
   - Color-coding or symbols for quick scan (✅ ⚠️ ❌ or 1–5)

3. **Pricing normalization (critical — most common error)**
   - Convert all to per-unit, per-user, or per-transaction basis
   - 3-year TCO including: license, implementation, training, support, integrations, overage estimates, expected price increases
   - Include hidden costs: data export, SSO premium tier, sandbox, dedicated environments
   - Adjust for term-length differences (12 vs 36 month)
   - Currency normalization

4. **Reference checks**
   - 3 references each ideally; if vendor refuses, flag
   - Same questions to each reference (apples-to-apples)
   - Get one customer with similar profile to user; one larger; one similar-size

5. **Functional fit deep dive**
   - For must-haves, verify in demo (not from RFP marketing language)
   - Distinguish: shipping today / on roadmap / would build / customization required

6. **Risk register**
   - Per vendor, top 3 risks (financial, technical, commercial, strategic)
   - Per vendor, top 3 mitigations

7. **Score, then debate**
   - Compute weighted scores
   - Surface results to evaluation team for sanity check
   - Adjust scores only with rationale documented; never adjust weights after scoring

8. **Recommendation**
   - Clear winner with rationale
   - Second place ranking
   - Where each loser fell short
   - Conditions on the recommendation ("recommend X subject to negotiated terms on Y")

9. **Negotiation lever map**
   - For the recommended vendor, list 3–5 concessions worth pursuing
   - Use the runners-up as leverage (don't reveal pricing, do reveal capability)

## Output contract

```json
{
  "decision_context": "Selecting CDP for mid-market FinServ; 3-year horizon",
  "vendors": ["Acme", "Beta", "Gamma"],
  "criteria": [
    {"name": "Functional fit", "weight": 30, "rubric": "1-5 scale..."},
    {"name": "TCO 3yr", "weight": 20},
    {"name": "Security/compliance", "weight": 15},
    {"name": "Implementation risk", "weight": 10},
    {"name": "References", "weight": 10},
    {"name": "Vendor viability", "weight": 10},
    {"name": "Roadmap fit", "weight": 5}
  ],
  "scores": [
    {"vendor": "Acme", "scores": {"Functional fit": 4, "TCO 3yr": 3, "...": "..."}, "weighted_total": 78.5},
    {"vendor": "Beta", "scores": {...}, "weighted_total": 71.0},
    {"vendor": "Gamma", "scores": {...}, "weighted_total": 67.5}
  ],
  "tco_3yr_usd": {"Acme": 1240000, "Beta": 980000, "Gamma": 1450000},
  "must_haves_pass_fail": {
    "Acme": {"SOC 2 Type II": "pass", "GDPR DPA": "pass"},
    "Beta": {"SOC 2 Type II": "fail (Type I only)", "GDPR DPA": "pass"}
  },
  "gap_analysis": [
    {"vendor": "Acme", "gaps": ["No native Salesforce CDP connector"], "mitigation": "Use webhook-based integration; vendor confirms native is on Q4 roadmap"}
  ],
  "risk_register": [
    {"vendor": "Gamma", "risk": "Series B, 14 months runway in current macro", "severity": "High"}
  ],
  "recommendation": {
    "primary": "Acme",
    "rationale": "Highest weighted score; better roadmap fit; TCO acceptable; only material gap has clear mitigation",
    "secondary": "Beta",
    "conditions": ["Negotiate SOC 2 Type II evidence within 90 days", "Push for Salesforce connector inclusion in 2027 commit"]
  },
  "negotiation_levers": ["Multi-year discount", "Implementation fee waiver", "Sandbox environment included"]
}
```

## Edge cases & failure modes

- **Vendor refuses references** — significant red flag; weight accordingly
- **Apples-to-oranges pricing** — common; do not compare list prices, compute TCO
- **Demo vs. reality** — capabilities shown in demo may be staged; verify with references and free trial
- **Incumbent bias** — known vendors get higher comfort scores by default; consciously discount or score blind on functional dimensions
- **Salesperson bias** — eval team may favor the rep they like; separate functional scoring from commercial relationship
- **Roadmap promises** — discount future commitments; score on shipping capability + write roadmap commits into contract
- **Reseller / channel pricing** — opaque; insist on direct quote
- **Multi-product bundles** — confusing TCO; isolate the product needed
- **Free tier strategy** — true comparison must include scale-up to expected usage
- **Open-source self-host options** — include even if not pitched as alternative
- **Geographic differences** — vendor pricing varies by region; ensure consistent geo basis
- **Audit defensibility** — preserve scoring rationale, weights set BEFORE proposals, change log if anything edited

## Disclaimers

- Comparison reflects current understanding; verify against signed terms
- Roadmap commitments should be in the contract, not just the proposal
- Recommendation is for evaluation team; final decision per buyer governance

## Related skills

- [[analyze-rfp]] — to set evaluation criteria from RFP requirements
- [[analyze-contract]] — to evaluate terms within each proposal
- [[research-company]] — for vendor viability deep dive
- [[research-competitor]] — for adjacent-vendor pressure
- [[decide-vendor]] — for final selection scoring with stakeholder vote
- [[write-memo]] — for the selection memo
- [[write-presentation]] — for the steering committee readout
