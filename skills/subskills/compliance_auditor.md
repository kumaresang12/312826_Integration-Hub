---
name: compliance_auditor
description: Check a document, system, process, or vendor artifact against a compliance checklist — SOC 2, ISO 27001, HIPAA, PCI-DSS, GDPR, internal policy. Produces a control-by-control verdict (met / partial / not met / not applicable) with evidence pointers and remediation actions. Use for pre-audit readiness, ongoing control monitoring, and third-party assessment.
---

# audit-compliance

Run a structured compliance audit: control-by-control evaluation against a chosen framework (or internal policy). Produces a findings register with evidence pointers, gap analysis, and remediation roadmap. Designed for internal audit, pre-external-audit readiness, third-party vendor assessment, and ongoing monitoring.

## When to use

Invoke this skill when:
- A SOC 2 / ISO / HIPAA / PCI / FedRAMP audit is approaching and readiness is needed
- An internal policy needs validation across systems / processes
- A vendor's compliance attestation needs to be evaluated
- A control library needs ongoing testing (e.g. quarterly)
- A self-attestation (e.g. CAIQ, SIG) is being completed
- A post-incident control review is needed

For initial regulation scoping use [[analyze-policy]] or [[research-regulation]]; this skill verifies controls against a known framework.

## Inputs

- **framework** (required): SOC 2 / ISO 27001 / HIPAA / PCI-DSS / GDPR / NIST 800-53 / CSA CCM / internal policy / custom
- **scope** (required): which systems / business units / data flows
- **evidence_sources**: policies, procedures, system reports, logs, screenshots, prior audit reports
- **assessment_type** (optional): `gap_assessment` (default), `readiness`, `formal_audit_simulation`, `vendor_assessment`
- **time_window** (optional): for evidence (e.g. last 90 days for SOC 2 Type II)
- **output_format** (optional): `markdown` (default), `xlsx` (controls register), `oscal` (machine-readable), `json`

## Framework references (high-level cues)

| Framework | Key elements |
|---|---|
| SOC 2 | Trust services criteria (Security, Availability, Confidentiality, Processing Integrity, Privacy); Type I (point-in-time) vs Type II (over time) |
| ISO 27001:2022 | ISMS + 93 Annex A controls (4 themes: org, people, physical, tech) |
| HIPAA | Privacy Rule, Security Rule (admin / physical / technical safeguards), Breach Notification Rule |
| PCI-DSS v4.0 | 12 requirements; SAQ levels; CDE definition; quarterly ASV scans |
| GDPR | Art. 5 principles, Art. 6 lawful basis, Art. 25 by design, Art. 32 security, DPIA, ROPA, breach 72h |
| NIST 800-53 | 20 control families; Low/Moderate/High baselines |
| CSA CCM | Cloud Control Matrix; multi-framework mapping |
| FedRAMP | Builds on 800-53; 3PAO; continuous monitoring |
| Internal policy | Org-specific control library |

## Workflow

1. **Confirm framework + scope**
   - Which framework, which version (frameworks update)
   - Which systems, business units, data flows in scope
   - Time window for evidence (point-in-time vs over-time)

2. **Load the control catalog**
   - Pull controls from the framework's official source
   - Map to internal control library (if exists)
   - Mark controls in scope vs out of scope (with rationale)

3. **For each control, evaluate**:
   - **Design adequacy**: is the control as designed sufficient to meet the requirement?
   - **Implementation**: is it actually in place?
   - **Operating effectiveness**: is it operating over the time window? (Type II)
   - **Evidence**: pointer to artifact(s) demonstrating each
   - **Verdict**: Met / Partial / Not Met / Not Applicable

4. **Evidence requirements per verdict**
   - **Met**: policy + procedure + evidence of execution (logs, screenshots, samples) over the window
   - **Partial**: control exists but doesn't fully cover; document gap
   - **Not Met**: missing or ineffective
   - **N/A**: control doesn't apply to scope; document why

5. **Evidence types**
   - Policy / procedure documents
   - System configuration screenshots (date-stamped)
   - Audit logs / SIEM extracts
   - Ticket / change records
   - Training completion records
   - Vendor attestations (sub-processors)
   - Penetration test reports
   - Vulnerability scan reports
   - DR / BCP test results
   - Sample reviews (e.g. quarterly access reviews)
   - Independent attestation (SOC reports from sub-processors)

6. **Sampling**
   - For population-based controls (e.g. "every change must have approval"): sample proportionally
   - Sample size depends on population and risk; typical 25 per population for Type II
   - Document sampling methodology

7. **Findings classification**
   - **No finding**: control met
   - **Observation**: minor; recommendation
   - **Deficiency**: control gap; needs remediation
   - **Significant deficiency**: material; needs prompt remediation
   - **Material weakness**: severe; may be reportable / qualify opinion

8. **Remediation roadmap**
   - Per gap: action + owner + due date + dependencies
   - Sequence by severity and dependency
   - Estimate effort (S/M/L)

9. **Cross-framework mapping**
   - When auditing against multiple frameworks, dedupe: one control often satisfies many
   - Use CSA CCM / Secure Controls Framework / OSCAL crosswalks

10. **Output**
    - Controls register with full status
    - Summary by control family
    - Findings list (sorted by severity)
    - Remediation roadmap
    - Evidence inventory
    - Open questions / clarifications needed

## Output contract

```json
{
  "framework": "SOC 2 Type II",
  "framework_version": "2017 TSC (with 2022 points of focus)",
  "scope": ["Production systems serving customer data"],
  "time_window": {"start": "2025-12-01", "end": "2026-05-31"},
  "summary": {
    "total_controls_in_scope": 87,
    "met": 71,
    "partial": 8,
    "not_met": 4,
    "not_applicable": 4,
    "findings_significant": 2,
    "findings_observation": 6
  },
  "controls": [
    {
      "id": "CC6.1",
      "criterion": "Common Criteria — Logical and Physical Access Controls",
      "control_name": "User access provisioning",
      "design_adequate": "yes",
      "implementation": "yes",
      "operating_effectiveness": "partial",
      "verdict": "partial",
      "evidence": [
        {"type": "policy", "ref": "Access Management Policy v2.3"},
        {"type": "log_sample", "ref": "Quarterly access review Q1 2026 — 25 of 247 users sampled"}
      ],
      "gap": "Q1 access review missed 2 terminated user accounts (still active for 4 and 7 days post-termination)",
      "severity": "deficiency",
      "remediation": {
        "action": "Automate deprovisioning trigger from HRIS; reduce manual gap",
        "owner": "IT Operations Lead",
        "due": "2026-08-31"
      }
    }
  ],
  "findings_by_severity": [
    {
      "severity": "significant_deficiency",
      "control": "CC7.2",
      "issue": "Continuous monitoring of production systems lacks coverage on data plane services",
      "remediation": "..."
    }
  ],
  "remediation_roadmap": [
    {"phase": "Immediate (30d)", "items": [...]},
    {"phase": "Pre-audit (90d)", "items": [...]}
  ],
  "open_questions": [
    "Confirm whether sub-processor X attestation covers our region"
  ],
  "evidence_gaps": ["No documented penetration test in time window — schedule before next audit"]
}
```

## Edge cases & failure modes

- **Evidence by attestation** (employee asserts control is in place) — weaker than artifact-based; weight accordingly
- **Compensating controls** — when primary control fails, compensating may satisfy; document
- **Inherited controls** (from cloud provider) — capture customer responsibilities vs provider responsibilities (shared responsibility model)
- **Audit fatigue** — same questions across many auditors; standardize evidence
- **Single point of failure on evidence keeper** — one person knows where evidence is; risk
- **Outdated policies** — policy in place but hasn't been refreshed in years; flag stale
- **Policy / practice mismatch** — policy says X, practice is Y; align before audit
- **Sampling bias** — picking convenient samples instead of representative; randomize
- **Sub-processor attestations** — relying on vendor SOC reports; verify they cover relevant trust criteria
- **Cross-jurisdiction** — same control may be evidenced differently for GDPR vs HIPAA
- **Frameworks updates** — ISO 27001:2022 differs from 2013; PCI v4 from v3.2.1
- **Custom controls** — internal-policy controls without standard testing approach; design tests first
- **Pen-test scope** — pen-test that doesn't cover audit scope is insufficient evidence
- **Privileged auditor** (internal) vs independent (external) — both needed at different times
- **Cherry-picking samples** — sampling all from good period; randomize across window

## Disclaimers

- Audit findings here are for internal readiness; formal opinion requires qualified auditor
- This is not legal advice or formal attestation
- Recommend independent verification before relying on findings for external use
- Framework interpretation evolves; refresh evidence prior to external audit

## Related skills

- [[analyze-policy]] — for initial framework mapping
- [[research-regulation]] — for framework scoping
- [[audit-pii]] — for PII / privacy-specific audits
- [[verify-claims]] — to verify specific compliance claims in marketing or attestations
- [[plan-project]] — for the remediation roadmap as a project
- [[communicate-status]] — for ongoing readiness status to leadership
