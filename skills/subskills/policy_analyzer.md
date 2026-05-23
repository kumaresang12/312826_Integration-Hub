---
name: policy_analyzer
description: Map regulatory documents, standards, and frameworks (GDPR, HIPAA, SOX, PCI-DSS, ISO 27001, NIST 800-53, DORA, AI Act) to internal controls and policies. Produces a requirements register, control mapping, gap analysis, and remediation plan. Use for compliance readiness, audit prep, and new regulation impact assessment.
---

# analyze-policy

Translate external regulatory and standards documents into actionable internal compliance work: extract every obligation, map it to existing controls, identify gaps, and produce a remediation roadmap. Optimized for risk, compliance, security, and legal teams.

## When to use

Invoke this skill when:
- A new regulation is published or amended (EU AI Act, DORA, NIS2, state privacy law) and impact assessment is needed
- An audit (SOC 2, ISO 27001, PCI, FedRAMP) is approaching and gap analysis is needed
- Internal policies must be mapped to multiple overlapping frameworks (control rationalization)
- Vendor / third-party compliance attestations need review against a framework
- A new contract introduces flow-down obligations (DPA, BAA, customer security addendum)

Always pair output with a disclaimer that this is not legal or regulatory advice.

## Inputs

- **policy_document** (required): the regulation, standard, or framework text; route through [[read-pdf]] / [[read-webpage]]
- **policy_type** (optional): `regulation`, `standard`, `framework`, `customer_contract`, `internal_policy`
- **internal_controls** (optional): existing control library (CSV/JSON/policy docs) — required for mapping mode
- **mode** (optional): `requirements_register` (default), `control_mapping`, `gap_analysis`, `remediation_plan`, `impact_assessment`, `multi_framework_crosswalk`
- **scope** (optional): which business units / systems / data types in scope
- **frameworks_to_crosswalk** (optional): list — for unified controls across SOC 2 + ISO + NIST etc.
- **output_format** (optional): `markdown` (default), `xlsx` (control register is naturally tabular), `json`

## Extraction targets

1. **Document metadata**
   - Issuing body, version, effective date, transition periods, jurisdiction
   - Scope of applicability (size threshold, sector, data type, geography)
   - Enforcement authority and penalties (e.g. GDPR up to 4% of global turnover)

2. **Definitions**
   - Defined terms — obligations often turn on these (e.g. "personal data" under GDPR ≠ PII under US frameworks)
   - Capture verbatim; do not paraphrase

3. **Obligations**
   - Every "shall", "must", "is required to", numbered requirement
   - For each: who must do it, what they must do, when, how to evidence

4. **Rights granted** (to subjects, consumers, employees, etc.)
   - Right of access, deletion, portability, opt-out, etc.
   - Response timelines (e.g. 30 days for GDPR DSR)

5. **Documentation requirements**
   - Records to maintain (DPIA, ROPA, risk assessments, audit logs)
   - Retention periods

6. **Notification & reporting**
   - Breach notification timelines (e.g. 72h to regulator under GDPR)
   - Annual / periodic filings

7. **Third-party / vendor obligations**
   - Flow-down requirements (DPA / BAA / processor terms)
   - Due diligence requirements
   - Sub-processor notification

8. **Technical & organizational measures**
   - Specific safeguards required (encryption, access controls, MFA, etc.)
   - Risk-based vs prescriptive
   - State-of-the-art language (evolving standard)

9. **Governance**
   - Required roles (DPO, security officer, AI risk officer)
   - Board / management oversight requirements
   - Training requirements

10. **Penalties & enforcement**
    - Fine structures
    - Private right of action
    - Class action exposure

11. **Cross-references**
    - Other frameworks referenced
    - Industry-specific overlays

## Workflow

1. **Ingest the full document**
   - Read end to end; regulations are often interpreted by section interaction
   - Capture article / section numbers — they're the citation backbone
   - For long regulations, use [[write-summary]] for an executive overview alongside the analysis

2. **Extract definitions first**
   - Build the glossary; many compliance disputes turn on definitions
   - Note where definitions overlap or differ from related frameworks

3. **Build the requirements register**
   - One row per discrete obligation
   - Columns: Req ID | Source ref (Article §) | Obligation Text | Actor (Controller/Processor/etc.) | Trigger | Action | Timeline | Evidence | Penalty
   - Tag by: domain (data, security, governance, transparency, vendor) and risk tier

4. **Apply scope**
   - For each requirement, determine applicability to user's organization based on:
     - Size threshold (e.g. DORA applies to financial entities + critical third parties)
     - Geography (which entities trigger jurisdiction)
     - Data types in scope
     - Activities (controller vs processor; provider vs deployer under AI Act)
   - Mark as applicable / partially applicable / out of scope with rationale

5. **Map to internal controls (mode=`control_mapping`)**
   - For each applicable requirement, find existing controls
   - Mark: `fully_met` / `partially_met` / `not_met` / `compensating`
   - Capture evidence pointers: policy doc, system control ID, audit log, vendor attestation
   - Many-to-many: one control may satisfy multiple requirements; one requirement may need multiple controls

6. **Gap analysis (mode=`gap_analysis`)**
   - List every requirement that's not fully met
   - For each gap: risk (likelihood × impact), effort (S/M/L), owner, target date
   - Distinguish: policy gaps (we don't have the policy), implementation gaps (policy exists but not consistently followed), evidence gaps (we do it but can't prove it)

7. **Remediation plan (mode=`remediation_plan`)**
   - Sequence gaps by risk and dependency
   - Group into work streams (policy authoring, technical implementation, vendor management, training)
   - Surface what needs board / executive attention vs. operational

8. **Multi-framework crosswalk (mode=`multi_framework_crosswalk`)**
   - For each control, list which frameworks it satisfies
   - Optimize: one control satisfying 5 frameworks > 5 controls each satisfying one
   - Use industry crosswalks (SCF, UCF, OSCAL) as starting templates

9. **Impact assessment (mode=`impact_assessment`)** — for new regulation
   - Affected business units, systems, data
   - Net new requirements vs. already-satisfied via existing frameworks
   - Estimated effort & cost
   - Critical path to effective date
   - Customer / vendor contract impacts
   - Required disclosures (board, regulator, market)

10. **Output**
    - Top: applicability summary + headline risks
    - Requirements register (full)
    - Control mapping or gap matrix
    - Remediation roadmap with owners and dates
    - Open questions for legal / regulator clarification
    - Disclaimers

## Common frameworks (high-level cues)

| Framework | Focus | Tells |
|---|---|---|
| GDPR | EU personal data | Articles 1–99; DPIA, ROPA, DSR, DPO, 72h breach |
| CCPA / CPRA | CA consumer data | Right to know/delete/correct/opt-out; "sensitive PI" |
| HIPAA | US health data | PHI, Privacy Rule, Security Rule, BAA, breach 60d |
| PCI-DSS | Payment card data | 12 requirements, SAQ levels, CDE, segmentation |
| SOX | Financial reporting | 302/404 certifications, ICFR, key controls |
| SOC 2 | Service org controls | Trust services criteria; Type I vs II |
| ISO 27001 | InfoSec management | Annex A (93 controls in 2022); ISMS, risk treatment |
| ISO 27701 | Privacy extension | Builds on 27001 |
| NIST 800-53 | US federal controls | 20 control families; baselines (Low/Mod/High) |
| NIST CSF | Cybersecurity framework | Identify / Protect / Detect / Respond / Recover |
| FedRAMP | US cloud auth | Baselines, 3PAO, continuous monitoring |
| DORA | EU financial resilience | ICT risk, third-party, incident reporting |
| NIS2 | EU cybersecurity | Sector-wide; essential vs important entities |
| EU AI Act | AI systems | Risk tiers (prohibited / high / limited / minimal); provider vs deployer |
| BAA / DPA | Contract addenda | Specific obligations flow-down |

## Output contract

```json
{
  "policy": {
    "name": "EU AI Act",
    "version": "Reg 2024/1689",
    "effective_date": "2026-08-02",
    "issuer": "European Union",
    "jurisdiction": "EU + extraterritorial"
  },
  "applicability": {
    "in_scope": true,
    "rationale": "Provider of high-risk AI system (Annex III, point 4)",
    "applicable_articles": ["6", "9-15", "16-29", "43"]
  },
  "requirements": [
    {
      "id": "R-AIA-01",
      "source_ref": "Article 9",
      "obligation": "Establish, implement, document and maintain a risk management system",
      "actor": "Provider",
      "trigger": "Throughout AI system lifecycle",
      "timeline": "Continuous",
      "evidence_needed": "Risk management documentation, version history",
      "penalty": "Up to €15M or 3% global turnover"
    }
  ],
  "control_mapping": [
    {
      "req_id": "R-AIA-01",
      "control_id": "CTL-AI-001",
      "control_name": "AI risk management procedure",
      "status": "partially_met",
      "evidence": "policies/ai-risk-mgmt-v0.3.docx",
      "gap": "Procedure drafted but not yet operational; v1 sign-off pending"
    }
  ],
  "gaps": [
    {
      "req_id": "R-AIA-04",
      "description": "Conformity assessment not yet scoped",
      "risk": "High",
      "effort": "L",
      "owner": "Head of AI Governance",
      "target_date": "2026-12-31"
    }
  ],
  "remediation_roadmap": [
    {"phase": "Q3 2026", "items": [...]},
    {"phase": "Q4 2026", "items": [...]}
  ],
  "open_questions": [
    "Interpretation of 'substantial modification' under Article 43(4) — pending guidance"
  ],
  "executive_summary": "...",
  "disclaimer": "Not legal advice; engage qualified counsel for interpretation."
}
```

## Edge cases & failure modes

- **Regulation in draft / consultation** — interpret with caveat; flag final text may change
- **Multiple overlapping frameworks** — start with the most prescriptive; map up to others to avoid duplication
- **Member-state implementations** (EU directives) — directives become national law with variation; need country-specific overlay
- **Sector-specific overlays** (healthcare, finance, critical infrastructure) — apply sector rules in addition to base framework
- **Extraterritorial application** — GDPR, CCPA, AI Act all reach beyond their home jurisdictions; assess based on activity, not just entity location
- **Vendor / third-party flow-down** — your obligations create their obligations; cascade requirements via contracts
- **Conflicting requirements across frameworks** — surface conflicts; choose the most stringent and document the rationale
- **Standards updates** — ISO 27001:2022 differs from 2013; PCI-DSS v4 from v3.2.1; pin to version
- **Translated regulations** — official translations exist; do not rely on machine translation for compliance interpretation
- **Privileged / attorney-client material** — restrict distribution; mark as privileged
- **Pending case law / regulator guidance** — track and refresh; analysis is point-in-time

## Disclaimers (always include)

- This analysis is not legal or regulatory advice
- Final compliance decisions require qualified counsel
- Regulatory interpretation evolves; refresh periodically
- Mapping is generated and should be validated by subject-matter experts

## Related skills

- [[read-pdf]] / [[read-webpage]] — to ingest the policy text
- [[analyze-contract]] — when a regulation creates contractual flow-down obligations
- [[write-memo]] — to communicate impact to leadership
- [[write-report]] — for full gap analysis report
- [[write-presentation]] — for board / audit committee readouts
