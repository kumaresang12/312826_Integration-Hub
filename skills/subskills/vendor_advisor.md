---
name: vendor_advisor
description: Vendor selection scoring — pick a winner from a short list, with weighted multi-stakeholder scoring, conditions on the recommendation, and an audit-defensible decision record. Use after [[compare-vendors]] has produced the analysis and the decision team needs to score and select.
---

# decide-vendor

Take the output of vendor comparison and turn it into a defensible selection: multi-stakeholder weighted scores, sensitivity check, conditions, and decision record suitable for audit. The matrix doesn't decide for you, but it should make the decision explicit and reviewable.

## When to use

Invoke this skill when:
- A vendor short list has been evaluated and the team needs to pick a winner
- Multiple stakeholders need to score and the outcome must be transparent
- Procurement / audit needs a documented selection rationale
- A renewal decision needs the same rigor as a new purchase

For the analysis itself use [[compare-vendors]]; for general option decisions use [[compare-options]].

## Inputs

- **vendors** (required): finalists (typically 2–3)
- **criteria & weights** (required): locked BEFORE scoring (avoids post-hoc bias)
- **stakeholders** (required): scorers with their roles and weighting
- **prior_analysis** (required): the [[compare-vendors]] matrix or equivalent
- **constraints**: hard floors (budget, certifications, term)
- **conditions_template** (optional): preferred concessions to seek from winner
- **output_format** (optional): `markdown` (default), `xlsx`, `decision_record`, `json`

## Scoring framework

1. **Per criterion**: 1–5 scale with rubric anchors (NOT "good / bad" — anchor language: 1 = "Significantly below alternatives"; 3 = "Acceptable"; 5 = "Clearly best in class")
2. **Per stakeholder**: each scorer scores all vendors on all criteria
3. **Per criterion weight**: locked
4. **Per stakeholder weight** (optional): if some stakeholders' opinions matter more (executive sponsor, technical lead) — keep this explicit
5. **Aggregate**: weighted average across stakeholders → per criterion → weighted across criteria → vendor score
6. **Tie-breaking**: criteria pre-ordered for tie-break OR additional dimension introduced

## Workflow

1. **Lock criteria & weights** — get sign-off from sponsor BEFORE scoring; record date and version
2. **Distribute scoring sheet** — each stakeholder scores independently first (avoids anchoring)
3. **Collect & reconcile**
   - Surface large divergences (one scorer rates X a 5, another rates a 1 — discuss)
   - Often resolves a real misunderstanding about evidence
4. **Compute weighted scores**
   - Show: per-criterion totals, per-vendor totals, ranking
5. **Sensitivity analysis**
   - Vary one weight ±10 — does the ranking flip?
   - If yes, decision is fragile — surface and discuss
6. **Surface trade-offs**
   - Winner's weaknesses
   - Runner-up's strengths
   - Where the loser deserves recognition
7. **Identify conditions on the recommendation**
   - Concessions to seek (price, terms, roadmap commits)
   - Pre-execution requirements (security review, legal redlines, reference call)
8. **Document the decision record**
   - Decision date, decision-makers, dissenting views
   - Criteria + weights (immutable)
   - Scores + rationale
   - Conditions
   - Re-evaluation triggers (when this gets revisited)
9. **Pre-execution checklist**
   - Contract redlines per [[analyze-contract]]
   - Security review
   - DPA / regulatory paperwork
   - Internal approvals
10. **Loser communication**
    - For losing vendors who invested significantly: respectful decline with brief reason
    - Per procurement policy (some jurisdictions require disclosure)

## Stakeholder roles

| Role | Typical weight | Focus |
|---|---|---|
| Sponsor / business owner | High | Strategic fit, ROI |
| Technical lead | High | Functional fit, architecture, ops |
| Security / compliance | High (gating) | Certifications, controls, risk |
| Procurement | Medium | Commercial terms, TCO, vendor viability |
| End user representatives | Medium | UX, adoption likelihood |
| Finance | Medium | Budget, payment terms, escalation |
| Legal | Gating | Contract risk, IP, indemnity |

## Output contract — Decision Record

```json
{
  "decision_id": "VS-2026-018",
  "decision_date": "2026-05-22",
  "decision": {
    "selected_vendor": "Acme CDP",
    "runner_up": "Beta CDP",
    "ranking": ["Acme CDP", "Beta CDP", "Gamma CDP"]
  },
  "criteria_and_weights": [
    {"name": "Functional fit", "weight": 30, "rubric": "..."}
  ],
  "scoring": [
    {
      "vendor": "Acme CDP",
      "by_stakeholder": [
        {"stakeholder": "Tech lead", "scores": {"Functional fit": 4, "..." : "..."}, "weighted_total": 4.05},
        {"stakeholder": "Security", "scores": {...}, "weighted_total": 3.92}
      ],
      "aggregated_score": 4.01
    }
  ],
  "sensitivity": "Ranking holds across ±10% weight perturbations on top 3 criteria",
  "trade_offs": {
    "winner_weaknesses": ["TCO is 15% higher than runner-up"],
    "runner_up_strengths": ["Lower TCO; native Salesforce connector"]
  },
  "conditions": [
    "Negotiate exportable-schema clause into MSA",
    "Receive SOC 2 Type II report (Type I currently)",
    "Implementation fee waiver in exchange for 3-year commit"
  ],
  "preexecution_checklist": [
    "Contract redlines complete (Legal)",
    "Security review approved",
    "DPA signed",
    "Finance budget reservation",
    "Final reference call with Customer X"
  ],
  "stakeholders": [
    {"name": "...", "role": "CTO (sponsor)", "decision_authority": "A"},
    {"name": "...", "role": "Procurement", "decision_authority": "C"}
  ],
  "dissenting_views": ["Security flagged remaining risk on data residency until SOC 2 Type II report received"],
  "reevaluation_triggers": [
    "Vendor's ARR drops materially (Series B viability)",
    "Major regulatory change in EU data transfer",
    "Renewal review at end of year 2"
  ],
  "decision_record_version": "1.0",
  "approvers": [{"name": "CTO", "approved_at": "2026-05-22T14:00Z"}]
}
```

## Edge cases & failure modes

- **Scoring divergence not resolved** — if stakeholders disagree wildly, halt and align on evidence before re-scoring
- **Tied scores** — predefined tie-breaker criterion or sponsor decides explicitly
- **Sponsor pre-decided** — surface and address; consider whether scoring is genuine
- **Late new entrant** — late-arriving vendor disrupts process; either restart or document why excluded
- **Conflicts of interest** — scorer with relationship to vendor must disclose and abstain on relevant dimensions
- **Budget veto** — if winning vendor's TCO exceeds budget, decision must include funding plan or re-rank
- **Compliance gating** — pass/fail criteria that the "winning" vendor fails — vendor cannot be selected even if scoring is highest
- **Public-sector procurement** — strict procurement rules (FAR/DFARS, EU public procurement); decision record may need to follow templates
- **Multi-vendor split** — sometimes the right outcome is "primary X, secondary Y"; capture explicitly
- **Status-quo (renewal)** — incumbent advantage bias; consciously weight transition cost separately
- **Recordkeeping for audit** — preserve criteria, weights, scores, rationale, version-stamped

## Disclaimers

- Selection records are audit artifacts; preserve and version
- Recommendations are conditional on contract terms; sign-off is the final decision
- Re-evaluation triggers should be honored; don't lock into bad fit out of inertia

## Related skills

- [[compare-vendors]] — the analysis layer that feeds this decision
- [[compare-pricing]] — for the TCO inputs
- [[analyze-contract]] — for the term-sheet review of the winner
- [[research-company]] — for vendor viability deep dive
- [[write-memo]] — for the selection memo to leadership
- [[write-email]] — for the loser comms
- [[plan-rollout]] — for the implementation phase after selection
