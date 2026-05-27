---
name: healthcare_claim_reviewer
description: Review medical / healthcare insurance claims for completeness, coding accuracy, documentation support, payer rules, and likely denial drivers. Use for pre-submission review, denial-management triage, and audit. Surfaces missing documentation, code mismatches, and policy conflicts; does not adjudicate or provide medical advice.
---

# healthcare-claim-review

Pre-submission and post-denial review of medical / behavioral health claims (US-context: CMS-1500, UB-04). Checks completeness, code accuracy, medical-necessity documentation, payer policy compliance, and surfaces likely denial reasons. Designed for revenue cycle teams; not clinical decision support.

## When to use

Invoke this skill when:
- A claim batch needs pre-submission scrubbing before payer transmission
- Denied claims need root-cause triage before appeal or resubmission
- A coding audit needs structured review of sampled charts/claims
- A new clinic / specialty needs claims-quality baseline measurement
- A specific payer's denial rate has spiked

## Inputs

- **claims** (required): claim record(s) — typically EDI 837P / 837I or extracted equivalent
- **clinical_documentation** (required): chart notes, op notes, labs, imaging reports
- **payer** (required): government (Medicare / Medicaid) / commercial / managed care; specific plan if known
- **specialty** (optional): primary care / surgical / behavioral / radiology / etc.
- **mode** (optional): `pre_submission_scrub` (default), `denial_review`, `audit_sample`, `coding_validation`
- **coding_sets** (optional): ICD-10-CM, CPT/HCPCS, NDC, DRG, POS, modifiers
- **payer_policies** (optional): pre-loaded LCD / NCD / commercial policies
- **output_format** (optional): `markdown` (default), `xlsx` (claim register), `json`

## Extraction targets per claim

### Demographics & coverage
- Patient identifiers (consistent across claim + chart)
- Date of birth, sex
- Insurance ID, plan, group #
- Subscriber if different
- Eligibility / coverage on date of service
- Coordination of benefits if applicable

### Service details
- Date(s) of service
- Place of service (POS code)
- Type of bill (UB-04)
- Provider (rendering, billing, supervising, ordering) NPIs
- Facility
- Specialty / taxonomy code

### Coding
- Diagnosis codes (ICD-10-CM) — primary + secondary; sequenced correctly
- Procedure codes (CPT / HCPCS) — with appropriate modifiers
- Units / quantity
- Drug codes (NDC) for J-codes
- DRG (inpatient)
- Revenue codes (UB-04)

### Documentation linkage
- Does the chart support the codes?
- For E/M: history + exam + decision-making meet level billed (or, post-2021 outpatient, MDM or time supports level)
- For procedures: op note documents the specific code(s) billed
- For DME / supplies: order, medical necessity statement, signed
- For incident-to: supervision documented
- For observation: hours documented

### Medical necessity
- Diagnoses justify procedures per payer policy (LCD / NCD / commercial)
- Frequency limits respected
- Step-therapy / prior auth requirements met
- Experimental / investigational flags

### Modifiers
- Bilateral (-50), distinct service (-59 / -XS/XU/XE/XP), staged (-58), repeat (-76/-77), MFR (-26 / -TC), assistant surgeon, etc.
- Modifier-procedure compatibility

### Edits
- NCCI (National Correct Coding Initiative) pair edits + modifier overrides
- MUE (Medically Unlikely Edits) — units exceeding allowable
- Add-on code primary-code dependencies
- Bundling rules

### Submission integrity
- All required loops / segments (EDI)
- Provider taxonomy matches NPI
- Place of service ↔ procedure compatibility (e.g. inpatient-only codes)
- Calculations (charges, units) consistent

## Common denial drivers (checklist)

| Category | Common causes |
|---|---|
| Eligibility | Coverage lapsed; wrong plan; subscriber mismatch |
| Coordination of benefits | Primary not billed first; COB info missing |
| Coding | Invalid / deleted code; missing modifier; incorrect sequence |
| Medical necessity | Diagnosis doesn't support procedure per LCD/commercial policy |
| Prior auth | Not obtained; expired; service exceeds authorized scope |
| Frequency | Service exceeds payer frequency limits |
| Duplicate | Same service billed twice |
| Bundling | Procedure included in another billed code (NCCI) |
| Documentation | Code unsupported by chart |
| Provider | NPI not enrolled / not contracted; taxonomy mismatch |
| Timely filing | Submitted after payer deadline |
| Place of service | POS doesn't match service / setting |

## Workflow

1. **Validate intake** — claim + chart present; minimal demographics consistent
2. **Eligibility check** — coverage on DOS (verify if access to payer eligibility API)
3. **Coding completeness** — required fields populated; codes are current (not deleted/replaced)
4. **Documentation-to-code mapping** — for each procedure/E&M code, locate chart documentation supporting
5. **Medical necessity** — diagnoses vs payer policy (LCD/commercial) for the procedure
6. **Modifier audit** — correct modifiers applied; not abused
7. **Edits**:
   - NCCI procedure-procedure edits
   - MUE units checks
   - Add-on code rules
   - Bundling
8. **Place-of-service consistency**
9. **Provider data integrity** — NPIs, taxonomy
10. **Compute claim risk score** — likelihood of denial
11. **Per finding, recommend action**:
    - Hold and remediate (add documentation, append modifier, re-code)
    - Submit with appeal-ready note
    - Submit as-is
    - Escalate to physician (when documentation gap requires clinical addendum)
12. **For denial-review mode**:
    - Map denial reason code (CARC/RARC) to actionable cause
    - Identify which finding above maps to the denial
    - Recommend: appeal / corrected claim / write-off

## Output contract

```json
{
  "claim": {
    "id": "...",
    "patient": "[de-identified]",
    "payer": "Medicare",
    "dos": "2026-05-10",
    "provider_npi": "1234567890",
    "billed_charges_usd": 1240
  },
  "risk_score": "high",
  "findings": [
    {
      "severity": "high",
      "category": "medical_necessity",
      "issue": "CPT 93970 billed with primary dx I10 (essential HTN); Medicare LCD L33627 requires venous-symptom dx (e.g. I83.x)",
      "evidence": "Chart documents leg swelling and varicosities; not coded",
      "recommended_action": "Add ICD-10 I83.93 from chart; resubmit",
      "owner": "Coder"
    },
    {
      "severity": "medium",
      "category": "modifier",
      "issue": "CPT 17110 + 11750 same date — NCCI edit requires -59 / -XS",
      "recommended_action": "Append -XS to 11750 (separate structure)",
      "evidence": "Op note describes distinct anatomic site"
    },
    {
      "severity": "low",
      "category": "documentation",
      "issue": "E/M 99214 — MDM elements present but documentation cursory",
      "recommended_action": "Submit as-is; flag provider for documentation feedback"
    }
  ],
  "summary": {
    "would_submit": false,
    "blocking_items": 1,
    "resolution_required_from_provider": false,
    "resolution_required_from_coder": true
  },
  "warnings": ["Review by certified coder recommended before submission"],
  "disclaimers": ["Not legal, medical, or coding-certification advice. CPT codes © AMA. Final review by qualified professional required."]
}
```

## Edge cases & failure modes

- **Behavioral health** — different documentation and codes; specific time-based rules
- **Telehealth** — POS and modifier requirements changed post-COVID; ongoing flux
- **Multi-payer** — same service, different rules per payer
- **Bundled / Episode** — episode-of-care payment models override fee-for-service rules
- **State Medicaid variation** — every state different
- **Coding updates** — ICD-10-CM and CPT update annually (Oct 1 / Jan 1); use current
- **PHI handling** — claim data is PHI under HIPAA; secure storage and minimum necessary
- **Documentation in scanned PDFs** — OCR may distort; flag low-confidence
- **Physician-only judgments** — medical necessity ultimately a clinical determination
- **Upcoding / fraud signals** — surface patterns for human review; don't accuse
- **DRG validation (inpatient)** — clinical validation requires CDI / clinician
- **Denials with vague reason codes** — CO-16, CO-50 etc. may need payer call to clarify
- **Appeal timelines** — vary by payer; track strictly
- **External data feeds** — payer eligibility APIs require auth and have rate limits
- **CMS-1500 vs UB-04** — professional vs facility — different fields

## Disclaimers

- Not medical, legal, or coding-certification advice
- Final billing requires certified coder / biller review
- CPT codes © AMA; HCPCS / ICD-10-CM are CMS/WHO works; observe licensing
- Coding rules and payer policies evolve; refresh against current sources
- Privacy: claim data is PHI under HIPAA; handle per BAA and minimum-necessary

## Related skills

- [[read-pdf]] — to ingest chart notes
- [[extract-data]] — to extract codes/dx from EDI / EHR exports
- [[audit-pii]] — for PHI handling
- [[analyze-policy]] — for payer policy gap analysis
- [[clean-data]] — for claim data normalization
- [[write-memo]] — for revenue cycle leadership briefings
