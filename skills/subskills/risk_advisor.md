---
name: risk_advisor
description: Risk scoring against a framework — identify, score (likelihood × impact), prioritize, assign mitigations, and produce a risk register. Use for project risk, operational risk, vendor risk, security risk, change risk, and integrated enterprise risk. Defaults align with ISO 31000 / COSO ERM.
---

# decide-risk

Take a context (project, system, vendor, change, business unit) and produce a structured risk assessment: identified risks, scored on a defined matrix, prioritized, with assigned mitigations and owners. Output is suitable for a risk register that can be tracked over time.

## When to use

Invoke this skill when:
- A project / initiative needs a risk register
- A vendor / third-party risk assessment is needed
- A change (release, rollout, reorg) needs a risk pass
- A periodic operational / enterprise risk review is due
- An incident or near-miss requires a control gap assessment
- A compliance / audit cycle needs risk scoring

## Inputs

- **scope** (required): what's being assessed (project / system / vendor / business unit / change)
- **framework** (optional): `iso_31000` (default), `coso_erm`, `nist_rmf`, `vendor_risk`, `change_risk`, `custom`
- **matrix** (optional): likelihood × impact scale (3x3 / 5x5 default)
- **context**: stakes, regulatory exposure, dependencies
- **existing_controls** (optional): list of current controls — relevant for residual-risk scoring
- **risk_appetite** (optional): tolerance levels
- **output_format** (optional): `markdown` (default), `xlsx` (register), `json`

## Standard taxonomy

Risk categories — adapt to scope:

| Category | Examples |
|---|---|
| Strategic | Market shift, competitive disruption, mission misalignment |
| Operational | Process failure, key person dependency, capacity, supply chain |
| Financial | Liquidity, FX, credit, fraud, accounting error |
| Technology | Outage, data loss, security breach, technical debt, vendor failure |
| Compliance / Regulatory | Reg breach, fines, license loss, evolving rules |
| Reputational | Public incident, customer trust, social media |
| People | Attrition, ER/HR, safety, key-person risk |
| Project | Schedule, scope, cost, quality, dependency |
| Vendor / third-party | Vendor failure, lock-in, data risk, sub-processor |
| Legal | Litigation, contract, IP |
| Macro | Geopolitical, FX, pandemic, climate |

## Workflow

1. **Define scope & risk appetite** — what counts as "in scope"; how much loss is tolerated
2. **Identify risks** — multiple methods:
   - Brainstorm with stakeholders
   - Document review (prior incidents, near-misses, audit findings, customer escalations)
   - Threat modeling (security)
   - Failure-mode analysis (operational)
   - Industry / regulator guidance for category-specific risks
3. **For each risk capture**:
   - Risk statement (cause → event → consequence; the "if-then-so" structure helps)
   - Category
   - Owner (single person)
   - Existing controls / mitigations
4. **Score**:
   - **Likelihood** (1–5, anchored): Rare → Unlikely → Possible → Likely → Almost certain (with frequency anchors, e.g. "<1 in 10 years" → ">1 per year")
   - **Impact** (1–5, anchored across dimensions): Negligible → Minor → Moderate → Major → Catastrophic; anchor across financial + operational + reputational + safety + regulatory
   - **Inherent risk** = L × I (no controls)
   - **Residual risk** = L × I given existing controls
5. **Categorize by zone**:
   - Critical (red): top priority — mitigate or escalate immediately
   - High (orange): mitigate; tracked weekly
   - Medium (yellow): tracked monthly
   - Low (green): accept or watch
6. **Treatment decision per risk** (the "4T" model):
   - **Treat** (reduce likelihood or impact via mitigation)
   - **Transfer** (insurance, contract indemnity, outsource)
   - **Tolerate** (accept — only above the line for genuinely low risks, or with explicit sponsor sign-off)
   - **Terminate** (stop the activity)
7. **Assign mitigations**:
   - Each mitigation: action + owner + due date + indicators of effectiveness
   - Distinguish: preventive (reduce likelihood) vs detective (reduce impact via early warning) vs corrective (reduce impact via response)
8. **Map controls to risks** — show the chain: risk → control → owner → evidence
9. **Bowtie analysis** (for top risks): causes → event → consequences; mitigations on each side
10. **Document risk register** — living artifact with version control and review cadence
11. **Review cadence** — weekly for critical, monthly for high, quarterly for medium, annually for low

## Scoring rubric (5×5 matrix)

| | 1 Negligible | 2 Minor | 3 Moderate | 4 Major | 5 Catastrophic |
|---|---|---|---|---|---|
| Financial | <$10K | $10K–$100K | $100K–$1M | $1M–$10M | >$10M |
| Operational | Minor inconvenience | 1 day disruption | 1 week | 1 month | Existential |
| Reputational | None | Internal noise | Local press | National press | Crisis |
| Regulatory | Note | Warning | Fine | Major fine | License loss |
| Safety | None | First aid | Lost-time injury | Serious injury | Fatality |

Adapt anchors per organization size and sector.

## Output contract

```json
{
  "scope": "Migration to new identity provider",
  "framework": "iso_31000",
  "risk_appetite": "Medium — willing to accept high likelihood × low impact, low likelihood × high impact OK with mitigation",
  "risks": [
    {
      "id": "R-001",
      "statement": "If the new IdP has an outage during cutover, authentication will fail and all users will be locked out for the duration",
      "category": "Technology",
      "owner": "Identity Architect",
      "inherent": {"likelihood": 3, "impact": 4, "score": 12, "zone": "High"},
      "existing_controls": ["Vendor SLA of 99.95%", "Dual IdP routing"],
      "residual": {"likelihood": 2, "impact": 3, "score": 6, "zone": "Medium"},
      "treatment": "Treat + Transfer",
      "mitigations": [
        {"action": "Pre-cutover dry run with rollback test", "owner": "...", "due": "2026-08-10", "type": "preventive"},
        {"action": "Real-time auth-failure dashboard with paging", "owner": "...", "due": "2026-08-15", "type": "detective"},
        {"action": "Documented manual revert runbook", "owner": "...", "due": "2026-08-15", "type": "corrective"}
      ],
      "tolerance": "Residual risk acceptable within appetite",
      "indicators": ["Auth failure rate >0.5% in any 5-min window", "Vendor health dashboard red"]
    }
  ],
  "register_summary": {
    "critical": 0,
    "high": 3,
    "medium": 7,
    "low": 4
  },
  "top_risks": ["R-001", "R-004", "R-009"],
  "open_actions": 12,
  "review_cadence": {"critical": "weekly", "high": "weekly", "medium": "monthly", "low": "quarterly"},
  "warnings": ["Residual scoring assumes mitigations are implemented as planned; revisit post-implementation"]
}
```

## Edge cases & failure modes

- **Risk that someone wants invisible** — political pressure to lower scores; preserve original scoring with rationale, surface escalation
- **Score inflation** — every risk red kills credibility; calibrate with anchors and benchmarks
- **Score deflation** — incentive to look clean; mandate independent review for top risks
- **Mitigation that doesn't reduce risk** — control claimed but no evidence of effectiveness; require proof
- **Aggregate / correlated risks** — multiple "medium" risks correlated = one "high"; surface cluster risk
- **Risks of known unknowns vs. unknown unknowns** — bowtie covers known; reserve capacity / runway for unknown unknowns explicitly
- **Single-point ownership impossible** (matrix orgs) — pick a coordinator with named contributors
- **Compliance-driven scoring** — some frameworks (e.g. SOX) prescribe specific scoring; follow the framework
- **Vendor risk lifecycle** — pre-contract, in-contract, exit — different risks at each phase
- **Change-board risks** — many small changes accumulate; risk-aggregate review at release boundary
- **Risk acceptance by the wrong person** — only the accountable owner with authority can accept; document who accepted what at what score

## Disclaimers

- Risk scoring is heuristic; calibrate with real-world data over time
- Risk register is a living artifact — schedule reviews
- Accepting risk doesn't make it go away; track tolerated risks too
- Not insurance / actuarial / regulatory advice for specific transactions

## Related skills

- [[analyze-policy]] — when compliance risks dominate
- [[analyze-contract]] — for the contractual risk lens on vendor risks
- [[research-company]] — for vendor viability inputs
- [[plan-project]] — for the risk register integrated into project plans
- [[communicate-stakeholder]] — to escalate / brief on top risks
- [[audit-compliance]] — to validate that controls are actually in place
