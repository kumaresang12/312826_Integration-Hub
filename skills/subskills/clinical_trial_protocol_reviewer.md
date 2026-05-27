---
name: clinical_trial_protocol_reviewer
description: Review clinical trial protocols against regulatory and scientific standards — ICH-GCP, SPIRIT, regulatory guidance (FDA / EMA / PMDA), institutional / sponsor SOPs. Identifies gaps, ambiguities, ethical considerations, statistical/operational risks, and inclusion/diversity concerns. Not clinical or regulatory adjudication.
---

# clinical-trial-protocol-review

Structured review of a clinical trial protocol document — verifying that required elements are present, scientifically sound, ethically appropriate, operationally feasible, and aligned with applicable regulations and SOPs. Designed for sponsor / CRO medical writers, regulatory affairs, biostatisticians, and IRB / ethics committee preparation. Not a substitute for the actual regulatory or ethics review.

## When to use

Invoke this skill when:
- A draft protocol needs internal review before IRB / ethics / regulatory submission
- A site needs to evaluate protocol feasibility before agreeing
- A protocol amendment requires impact assessment
- Existing protocols need template alignment (SPIRIT, ICH-GCP) ahead of audit
- Diversity/inclusion / equity audit of inclusion-exclusion criteria

## Inputs

- **protocol** (required): the protocol document
- **phase** (required): Phase 1 / 2 / 3 / 4, or NA (observational, real-world evidence)
- **therapeutic_area** (required)
- **type** (optional): drug / biologic / device / behavioral / digital health / combination
- **regions / jurisdictions** (required): drives applicable regulations (FDA, EMA, PMDA, MHRA, NMPA, etc.)
- **applicable_guidance** (optional): ICH-GCP E6(R3), ICH E9 (statistics), SPIRIT, CONSORT, sponsor SOPs
- **mode** (optional): `gap_check`, `scientific_review`, `feasibility`, `inclusion_diversity`, `full_review`
- **prior_versions** (optional): for amendments / change tracking
- **output_format** (optional): `markdown` (default), `annotated_document`, `xlsx`, `json`

## Standard protocol elements (SPIRIT 2013 + ICH-GCP)

A protocol should address:

1. **Administrative information** — title, registration, version, funding, roles, sponsor
2. **Background & rationale** — disease, intervention rationale, preclinical/clinical evidence, dose justification, choice of comparator
3. **Objectives & hypotheses** — primary, secondary, exploratory
4. **Trial design** — design type (RCT / single-arm / crossover / adaptive / platform), allocation ratio, blinding, framework (superiority / non-inferiority / equivalence)
5. **Methods**:
   - **Participants** — eligibility (inclusion / exclusion), setting, country/site list
   - **Interventions** — description, schedule, modifications, adherence, concomitant care
   - **Outcomes** — primary + secondary; measurement timing, instruments, definitions
   - **Sample size** — justification with assumptions, attrition allowance
   - **Recruitment**
   - **Randomization** — sequence generation, allocation concealment, implementation
   - **Blinding** — who blinded, mechanism, unblinding procedures
   - **Data collection** — methods, instruments validated, retention
   - **Data management** — entry, security, monitoring plan
   - **Statistical methods** — analysis populations (ITT / per-protocol), primary analysis, handling missing data, multiplicity, interim analyses, subgroup analyses
6. **Monitoring** — DMC / DSMB, interim analyses, stopping rules
7. **Harms** — definitions, collection, reporting (SAE timelines per ICH-E2A)
8. **Auditing** — frequency, scope
9. **Research ethics approval** — IRB / ethics committee
10. **Protocol amendments** — process
11. **Consent / assent** — process, materials, populations needing modified consent
12. **Confidentiality** — data privacy framework
13. **Declaration of interests** — sponsor, investigators
14. **Access to data** — investigator access, custom data sharing
15. **Ancillary & post-trial care** — provisions for participants
16. **Dissemination** — publication plan, registry updates
17. **Appendices** — informed consent, biological specimens, schedule

## Workflow

1. **Element checklist** — confirm presence of each SPIRIT element; flag missing
2. **Scientific rationale review**
   - Background supports the hypothesis
   - Dose justification adequate
   - Comparator choice ethically and scientifically appropriate
   - Endpoints are validated and clinically meaningful
3. **Design appropriateness**
   - Design matches the question
   - Blinding feasible and proper
   - Randomization specified
   - Adaptive features (if any) pre-specified with rules
4. **Eligibility review**
   - Criteria clinically necessary (over-restrictive criteria reduce generalizability)
   - Inclusion / exclusion ethically appropriate (avoid undue exclusion of women, minorities, elderly, comorbid)
   - Vulnerable populations: special protections
5. **Statistical review**
   - Sample size assumptions plausible
   - Primary analysis pre-specified
   - Multiplicity controlled
   - Interim analyses with proper alpha-spending
   - Missing data approach (multiple imputation? sensitivity analyses?)
6. **Safety**
   - Adverse event collection plan
   - SAE reporting per regulatory timelines (e.g. 7-day fatal / life-threatening; 15-day others under ICH-E2A)
   - DMC charter aligned with stopping rules
   - Unblinding procedure
7. **Operational feasibility**
   - Visit schedule realistic for participants
   - Burden assessment
   - Site requirements
   - Recruitment plausibility given inclusion criteria
8. **Ethical considerations**
   - Placebo use justified (no effective treatment OR add-on design)
   - Risk-benefit
   - Withdrawal procedures
   - Standard of care offered post-trial where applicable
9. **Diversity & inclusion**
   - Diversity action plan (FDA Diversity Action Plan guidance applies to Phase 3+)
   - Inclusion of pregnant / lactating / pediatric / geriatric where appropriate
   - Language accessibility of informed consent
   - Site selection diversity
10. **Regulatory alignment**
    - GCP compliance
    - Country-specific requirements
    - Pediatric requirements (PIP for EMA, PSP for FDA)
    - Special populations
11. **Privacy & data**
    - Data flow described
    - Pseudonymization / coding
    - International data transfer (if multi-country)
12. **Generate findings** — gap / ambiguity / risk / recommendation per item

## Output contract

```json
{
  "protocol": {"title": "...", "phase": "Phase 3", "indication": "...", "version": "v2.4", "date": "2026-04-15"},
  "regions": ["US (FDA)", "EU (EMA)", "UK (MHRA)"],
  "applicable_standards": ["ICH-GCP E6(R3)", "ICH E9 + E9(R1) Estimands", "SPIRIT 2013", "FDA Diversity Action Plan guidance"],
  "spirit_completeness": {
    "elements_present": 26,
    "elements_missing": 2,
    "missing": ["Plan for ancillary care", "Data sharing statement"]
  },
  "findings": [
    {
      "severity": "high",
      "category": "scientific",
      "section": "Section 6.2 — Statistical analysis",
      "issue": "Primary analysis is intention-to-treat but the protocol does not pre-specify handling of missing data; per ICH E9(R1) Estimands, missing data strategy should be linked to estimand of interest",
      "recommendation": "Add primary missing-data approach (e.g. mixed-effects model assuming MAR) and sensitivity analyses (e.g. pattern-mixture for tipping-point)"
    },
    {
      "severity": "high",
      "category": "diversity_inclusion",
      "section": "Section 4.1 — Inclusion criteria",
      "issue": "Excludes participants with eGFR <60 ml/min/1.73m² without scientific justification; this disproportionately excludes elderly and certain racial groups",
      "recommendation": "Justify exclusion based on safety profile OR relax cutoff to include moderate CKD with appropriate monitoring"
    },
    {
      "severity": "medium",
      "category": "operational",
      "section": "Section 5 — Visit schedule",
      "issue": "10 in-person visits over 24 weeks with 4-hour PK sampling at 3 visits may produce high attrition; remote visits not contemplated",
      "recommendation": "Consider hybrid visits where feasible; include attrition budget in sample size"
    },
    {
      "severity": "medium",
      "category": "safety",
      "section": "Section 7.3 — DMC charter",
      "issue": "Stopping rules for efficacy described but no explicit futility boundary",
      "recommendation": "Add futility analysis at interim if appropriate; coordinate with DMC charter"
    }
  ],
  "diversity_action_plan_assessment": {
    "applies": true,
    "addressed_in_protocol": false,
    "recommendation": "Add diversity action plan per FDA guidance — enrollment goals by race/ethnicity, sex, age; site selection strategy; outreach plans"
  },
  "regulatory_specific": {
    "FDA": ["Diversity Action Plan needed", "PSP required if pediatric extension planned"],
    "EMA": ["PIP needed if pediatric extension planned", "GDPR Article 89 / national law consultation"]
  },
  "open_questions": [
    "Confirm cross-border data transfer mechanism for EU data",
    "Confirm site list — current draft does not include any minority-serving institutions"
  ],
  "disclaimers": [
    "Protocol review support; not regulatory, ethics, or clinical advice.",
    "Final review by sponsor medical / regulatory / biostatistics / ethics required.",
    "Specific country requirements not exhaustively reviewed; local regulatory expert needed."
  ]
}
```

## Edge cases & failure modes

- **Adaptive / platform / basket / umbrella trials** — complex; require deep design review
- **First-in-human** — additional safety design; dose escalation rules; sentinel dosing
- **Vulnerable populations** (children, pregnant, prisoners, decisionally impaired) — heightened protections
- **Placebo controversy** — when standard of care exists, placebo may be ethically problematic
- **Decentralized trials** — additional considerations (consent at distance, drug shipping, remote monitoring)
- **Digital endpoints** — validation requirements; regulatory acceptance varies
- **Real-world evidence** — protocol for observational study has different elements
- **Cross-border multi-country** — harmonization vs local requirements
- **Diversity criticism gaps** — historic underrepresentation of women, minorities, elderly; recommend not just descriptive but operational fixes
- **Sponsor influence on design** — independence concerns; flag
- **Endpoint validity** — surrogate endpoints with weak link to clinical benefit
- **Sample size optimism** — assumptions unsupported by prior data
- **Site burden** — protocols that are technically feasible but operationally crushing
- **PHI handling** — HIPAA + GDPR + local
- **Animal-data extrapolation** — preclinical evidence; specific risks
- **Pediatric considerations** — assent + parental consent
- **Genetic / biobank consents** — separate consent, longer-term concerns

## Disclaimers

- Protocol review support; not regulatory, ethics, clinical, or statistical professional advice
- IRB / ethics review, regulatory authority review, and qualified medical/biostatistical sign-off remain primary
- Standards (ICH guidance) and regulatory guidance update; verify against current versions
- Country-specific requirements not exhaustively covered; engage local regulatory specialists

## Related skills

- [[analyze-policy]] — for regulatory framework mapping
- [[research-regulation]] — for current guidance landscape
- [[read-pdf]] / [[read-docx]] — to ingest protocols
- [[compare-documents]] — for amendments / version control
- [[audit-bias]] — for inclusion/diversity language review
- [[write-memo]] — for findings to sponsor / steering committee
