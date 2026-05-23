---
name: insurance_underwriting_assistant
description: Pull facts for underwriter review — applications, declarations, exposures, prior claims, inspections, loss runs, financials. Structures the file so underwriters can make pricing / accept / decline decisions efficiently. Does not underwrite or price; assists.
---

# insurance-underwriting-assist

Take an insurance submission (commercial, life, health, specialty) and produce a structured underwriting file: extracted exposures, prior loss history, risk signals, missing-information list, and recommended supplemental questions. Designed to make the underwriter faster; the underwriter still decides.

## When to use

Invoke this skill when:
- A new commercial submission needs review prep before underwriter touch
- A renewal needs to be packaged with exposure changes year-over-year
- A loss run needs analysis for renewal pricing input
- A life / health application needs medical / financial info synthesis
- Specialty (cyber, D&O, professional liability) submissions need claim history + risk-signal extraction
- Surplus / excess lines need account file review

## Inputs

- **submission** (required): application + supporting documents (ACORD forms, supplementals, loss runs, financials, inspection reports)
- **line_of_business** (required): GL / property / WC / auto / cyber / D&O / E&O / EPLI / life / health / disability / specialty
- **renewal_or_new** (required)
- **prior_year_file** (optional): for renewal comparison
- **carrier_guidelines** (optional): underwriting guide / appetite
- **rating_engine_inputs_needed** (optional): for hand-off to rating
- **output_format** (optional): `markdown` (default), `xlsx` (account summary), `json`

## Extraction targets

### Named insured
- Legal name + DBA
- FEIN / EIN
- Inception / incorporation date
- Operations / business description
- NAICS / SIC code
- Headcount / payroll (WC, EPLI)
- Subsidiaries / affiliates

### Operations
- Locations (count + type) with values
- Products / services
- Geographic distribution of revenue
- Notable customers / contracts
- Subcontractors / outsourced relationships

### Exposures (by line)
- **GL**: revenue, payroll, area, operations classifications
- **Property**: TIV, COPE (construction, occupancy, protection, exposure), schedule of locations
- **WC**: payroll by class code, by state
- **Auto**: schedule of vehicles, drivers, MVRs
- **Cyber**: revenue, records held (PII / PHI / PCI), security controls, hosting, vendors
- **D&O**: revenue, public/private, transactions, regulatory exposure
- **E&O / professional**: scope of services, contracts, prior claims
- **EPLI**: headcount, jurisdiction mix, prior HR history
- **Life / health (individual)**: medical, lifestyle, family history, financial

### Coverage requested
- Limits requested per coverage part
- Deductibles / retentions
- Sublimits requested
- Endorsements requested
- Effective date

### Loss history (5-year typical)
- Loss runs from prior carriers
- Per claim: date, type, status (open/closed), incurred, paid, reserves
- Patterns (frequency, severity, claim type concentration)
- Open large claims (potential development)
- Lessons-learned actions taken

### Risk controls
- Safety programs (WC, auto)
- Loss control recommendations completed/pending
- Cybersecurity controls (cyber)
- HR / training (EPLI)
- Quality systems

### Financial
- Revenue (3 years)
- Operating result, profitability
- Liquidity / leverage signals
- Audit opinion type
- Going concern flags

### Regulatory / legal
- Active litigation
- Regulatory actions, consent orders
- License status
- Compliance program (for D&O / E&O)

### Risk signals / red flags
- Operations outside appetite (per carrier guide if provided)
- Loss frequency/severity outliers
- Recent management / ownership change
- Geographic CAT exposure
- Industry-specific signals (e.g. retail cyber, healthcare HIPAA)

## Workflow

1. **Confirm line, account, term** — basic submission validity
2. **Inventory submitted documents** — flag missing standard items
3. **Extract per template** for the line of business (see targets)
4. **Loss-run analysis**
   - Trend across years
   - Concentration (one location? one cause?)
   - Severity bucketing
   - Frequency normalization (claims per $M revenue / per location / per vehicle)
   - Development of open claims
5. **Coverage analysis** — gap to standard offering; unusual limits / endorsements
6. **Apply carrier guidelines** (if provided)
   - Within appetite vs outside
   - Underwriting referral triggers
   - Required additional info
7. **Risk-signal pass** — surface concerns proactively
8. **Renewal-specific** (if applicable)
   - Year-over-year exposure changes
   - Loss-ratio trajectory
   - Premium-to-exposure trend
   - Account hygiene changes
9. **Missing info list** — explicit list of what underwriter needs to bind
10. **Recommended supplemental questions** — for things document review can't resolve
11. **Output the underwriting file** — structured for fast underwriter review + rating engine hand-off

## Output contract

```json
{
  "submission": {
    "named_insured": "Acme Mfg Co.",
    "line": "General Liability",
    "type": "renewal",
    "effective_date": "2026-07-01"
  },
  "exposures": {
    "operations": "Light manufacturing — metal components for HVAC industry",
    "naics": "332999",
    "revenue_usd": 18500000,
    "revenue_trend_3yr": "+12% CAGR",
    "payroll_usd": 4200000,
    "locations": [{"address": "...", "tiv_usd": 4500000, "operations": "manufacturing"}],
    "headcount": 84
  },
  "coverage_requested": {
    "GL_limits": "$1M/$2M",
    "products_completed_ops": "Included",
    "deductible_usd": 5000
  },
  "loss_history": {
    "carrier_period": "2021-2026",
    "claims_count": 7,
    "incurred_total_usd": 142000,
    "paid_total_usd": 88000,
    "reserves_usd": 54000,
    "open_claims": 1,
    "largest_claim_usd": 65000,
    "loss_ratio_3yr": 0.18,
    "trend": "stable",
    "patterns": ["Most claims at Location A; products-completed ops 3 of 7"]
  },
  "risk_signals": [
    {"severity": "medium", "issue": "Products-completed ops trending up YoY; review safety program", "recommended_follow_up": "Request safety program documentation update"},
    {"severity": "low", "issue": "New product line introduced 2025; no claims yet but extended-warranty exposure"}
  ],
  "appetite_check": "Within appetite per carrier guide (metal fab manufacturers); referral not required",
  "renewal_comparison": {
    "revenue_change_pct": 0.14,
    "loss_ratio_prior_3yr": 0.15,
    "loss_ratio_current_3yr": 0.18,
    "premium_recommendation_lens": "Rate-on-line increase justified by exposure growth; LR slightly up but within range"
  },
  "missing_info": [
    "Updated safety program documentation",
    "Subcontractor schedule"
  ],
  "recommended_supplemental_questions": [
    "Any recent recall / warranty action on products?",
    "Subcontractor insurance verification process?"
  ],
  "underwriting_decision_support": {
    "recommended_actions": ["Bind subject to receipt of safety program update"],
    "rating_engine_inputs": {
      "class_code": "...",
      "exposure_basis": "revenue",
      "exposure_amount": 18500000
    }
  },
  "disclaimers": ["This is information assistance; underwriting decisions remain with the licensed underwriter."]
}
```

## Edge cases & failure modes

- **Inconsistent data** across application vs prior file — surface and reconcile
- **Loss run from different carriers** with different fields — normalize before trending
- **Distorted loss ratio** by single shock claim — show with-and-without
- **Open claim development** — large open claim could blow up; flag
- **First-year submissions** with no loss history — rely on operations + industry benchmarks
- **Recent management / ownership change** — control environment may have changed; flag
- **Acquisitive growth** — exposure changes from M&A; need pro-forma
- **Schedule mismatches** — schedule of vehicles / locations not matching invoice classes
- **PII / PHI in submission** — apply confidentiality
- **Specialty submissions (cyber, D&O)** — require deep supplemental data; flag if absent
- **State-specific WC** — every state different; rate by state
- **Cross-border exposure** — surface and reroute if outside carrier license
- **CAT exposure stacking** — TIV concentration in CAT zones
- **Subjectivities** — quote subject to receipt of X by Y; track
- **Regulatory restrictions** — admitted vs surplus lines status
- **Privacy** — application data is personal data (life/health); apply privacy regime

## Disclaimers

- Not insurance / underwriting advice; licensed underwriter must make final decisions
- Loss-run data is point-in-time; subject to claim development
- Carrier appetite and rating change; verify against current guidelines

## Related skills

- [[read-pdf]] — to ingest ACORD forms, loss runs, inspection reports
- [[extract-data]] — to structure submission fields
- [[clean-data]] — to normalize loss runs across carriers
- [[analyze-spreadsheet]] — for loss-run trend analysis
- [[research-company]] — for context on the insured
- [[write-memo]] — for the underwriter briefing
