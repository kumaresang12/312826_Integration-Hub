---
name: buy_vs_build_advisor
description: Structured buy-vs-build (or build-vs-buy-vs-partner-vs-OSS) analysis — frames the choice, quantifies cost and risk, weights strategic factors, and produces a recommendation. Use when an org is deciding whether to build internal capability or procure / partner / adopt OSS for it.
---

# decide-buy-vs-build

Frame and score the canonical "should we build this or buy it?" decision, expanded to include partner and open-source as options where relevant. Produces a structured analysis a steering committee can act on.

## When to use

Invoke this skill when:
- A new capability is needed and the team is debating build vs. buy
- An existing in-house system is being reconsidered against a vendor
- A vendor renewal is up and the alternative of building is on the table
- An OSS-first or partner-first option is on the table
- A platform team needs to decide what to build vs. consume

## Inputs

- **capability** (required): what's being decided about — be specific
- **options** (optional): default = `build`, `buy`, `OSS_adopt`, `partner`, `do_nothing`
- **scope** (required): what the capability must do (must-haves + nice-to-haves)
- **scale** (required): expected usage volume + growth
- **constraints**: timeline, budget cap, team capacity, regulatory
- **strategic_context**: is this a differentiator or undifferentiated heavy lifting?
- **output_format** (optional): `markdown` (default), `xlsx`, `presentation_outline`, `json`

## Decision dimensions

### Strategic
- **Differentiation**: is this where the org wants to be distinctive vs. a commodity utility?
- **Strategic control**: how much control over evolution does the org need?
- **Talent magnet**: would building this attract / retain talent worth building it for?
- **Data sensitivity**: does the data require on-premises / private control?

### Cost (TCO over 3–5 years)
- **Build**: engineers (FTEs × loaded cost × duration), infra, ongoing maintenance, opportunity cost of alternative work, hire/ramp time
- **Buy**: license, implementation, integration, training, support, expected escalation
- **OSS**: ops staff, contribution/upstream commitment, vendor support contracts (e.g. Red Hat / Confluent), security patching
- **Partner**: rev-share, joint development, contract terms, dependency
- Include sunset / switching costs

### Time
- **Build**: design + build + harden + scale → typically 6–24 months for non-trivial
- **Buy**: select + procure + implement + integrate → 2–9 months
- **OSS**: deploy + harden + operationalize → 1–6 months
- **Partner**: contract + integrate → 1–6 months

### Risk
- **Build risk**: schedule, technical, key-person dependency, attrition
- **Buy risk**: vendor lock-in, viability, roadmap divergence, pricing changes
- **OSS risk**: maintenance burden, security patching, license risk, community decline
- **Partner risk**: dependency, alignment, contract exit, IP entanglement

### Fit
- **Coverage**: % of must-haves each option satisfies out of the box
- **Customization burden**: how much per-org work each requires
- **Roadmap alignment**: does external roadmap match internal needs?

### Operational
- **In-house ops capability**: are we ready to run it (OSS / build)?
- **Vendor relationship cost**: meetings, account mgmt, support overhead
- **Compliance overhead**: which option simplifies vs. complicates audits

## Workflow

1. **Sharpen the capability definition** — specific enough to evaluate options
2. **Generate options honestly** — include "do nothing", OSS, partner, even if buyer is biased; sometimes "do nothing for 6 months" is best
3. **Score must-haves** — drop options that fail must-haves
4. **Estimate TCO per option** — bottom-up build estimate; vendor quotes; OSS ops staff
5. **Time-to-value** per option
6. **Strategic test**: is this where we want to be different? If yes, build bias; if no, buy bias
7. **Risk register per option** — common failure modes
8. **Reversibility test**: how hard to switch later? Build often locks in; buy can lock in via integration; OSS often most portable
9. **Score against criteria** — use [[compare-options]] style decision matrix
10. **Recommendation with conditions** — "Buy X, conditional on negotiated terms Y" or "Build, conditional on hiring Z by date W"
11. **Pre-mortem**: "if we picked X and it failed, what was the cause?"

## Common heuristics (rules of thumb)

- **Build if** the capability is a differentiator AND you have the talent to build it AND you can sustain operations
- **Buy if** it's undifferentiated heavy lifting AND a credible vendor exists AND you can absorb their roadmap
- **OSS if** you have ops capability AND the project has a healthy community AND avoiding vendor lock-in is strategic
- **Partner if** capability is non-core AND a partner can move faster AND IP entanglement is manageable

## Output contract

```json
{
  "capability": "Customer identity (login, MFA, SSO, account recovery)",
  "options_evaluated": ["build", "buy_authN_vendor", "OSS_keycloak", "partner_aws_cognito"],
  "must_haves": [
    {"name": "SOC 2 + ISO 27001", "results": {"build": "fail (we don't have certs)", "buy": "pass", "OSS_keycloak": "depends on hosting", "cognito": "pass"}}
  ],
  "options_after_must_haves": ["buy_authN_vendor", "cognito"],
  "scoring": {
    "criteria": ["TCO 3yr", "Time to value", "Risk", "Strategic fit", "Reversibility"],
    "weights": [25, 20, 20, 15, 20],
    "scores": [
      {"option": "buy_authN_vendor", "TCO": 4, "TTV": 5, "Risk": 4, "Strategic": 3, "Reversibility": 3, "weighted": 3.85},
      {"option": "cognito", "TCO": 5, "TTV": 4, "Risk": 3, "Strategic": 2, "Reversibility": 2, "weighted": 3.35}
    ]
  },
  "tco_3yr_usd": {"buy_authN_vendor": 380000, "cognito": 240000},
  "time_to_value_months": {"buy_authN_vendor": 3, "cognito": 2},
  "risks": [
    {"option": "buy_authN_vendor", "risk": "Vendor lock-in via data schema", "mitigation": "Negotiate exportable schema commitment in MSA"}
  ],
  "recommendation": {
    "primary": "buy_authN_vendor",
    "rationale": "Better roadmap fit; lower reversibility risk than Cognito due to portable schema; only material gap is TCO premium (~$140K over 3yr) which is justified by strategic flexibility",
    "conditions": ["Negotiate data portability clause", "Re-evaluate at year 2 if usage grows >3x"]
  },
  "premortem_top_risks": ["Auth incident in year 2 from vendor outage with no failover", "Pricing model changes mid-contract"]
}
```

## Edge cases & failure modes

- **NIH bias** — "we could build it better" usually means "we'd enjoy building it"; honest estimate counters
- **Vendor capture** — "buy" champion has been pitched by sales; balance with independent reference checks
- **Hidden ongoing build cost** — building is the easy part; maintaining and improving it for years is the hidden cost
- **Hybrid options** — sometimes the answer is "OSS core + buy operations" or "buy now + build replacement later"; surface
- **Reversibility under-weighted** — for foundational systems, ability to switch later is huge
- **Talent argument cuts both ways** — building attracts some engineers, repels others; vendor adoption can free up engineers for higher-leverage work
- **Compliance fast-track** — buy often dramatically simplifies compliance posture (vendor brings certifications)
- **Data sovereignty / sensitivity** — sometimes only certain hosting models acceptable; constrains options
- **Strategic shift mid-project** — capability that started undifferentiated may become strategic later; design for reversibility
- **Make-the-decision-by-not-deciding** — endless analysis is itself a decision; surface time decay

## Disclaimers

- Decisions of this type benefit from a written record; preserve for audit and learning
- Estimates have inherent uncertainty; sensitivity-test the recommendation
- Revisit at agreed checkpoints; "buy" today doesn't preclude "build" later

## Related skills

- [[compare-options]] — for the general decision-matrix mechanic
- [[compare-vendors]] — to evaluate the "buy" alternatives in depth
- [[compare-pricing]] — for the TCO calculation on buy options
- [[research-market]] — for the vendor landscape
- [[plan-project]] — once decision is made and execution begins
- [[write-memo]] — for the formal recommendation memo
