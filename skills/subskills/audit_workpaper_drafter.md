---
name: audit_workpaper_drafter
description: Draft audit workpapers from source data — risk assessment, test of controls, substantive testing, lead schedules, tickmarks, evidence references. Use for internal audit, external assurance preparation, and SOX testing. Produces draft workpapers ready for auditor review and sign-off; not the formal audit opinion.
---

# audit-workpaper-draft

Generate draft audit workpapers from source data and procedures. Designed for internal audit / SOX testing / external-audit preparation. The workpaper IS the evidence trail; this skill structures the trail. Final review and sign-off by qualified auditor.

## When to use

Invoke this skill when:
- Internal audit / SOX cycle needs control-testing workpapers
- External-audit prep ("PBC list" — provided by client) requires structured workpapers
- A walkthrough or process narrative needs documentation
- A substantive test (sampling, recalculation, confirmation, analytical) needs to be papered
- Risk assessment requires structured documentation
- Compliance audit needs evidentiary support per [[audit-compliance]]

## Inputs

- **engagement** (required): audit name + period + standard (PCAOB / IIA / ISA / industry-specific)
- **objective** (required): what assertion / risk / control is being addressed
- **procedure_type** (required): risk_assessment / walkthrough / test_of_controls / substantive_test / analytical
- **source_data** (required): raw data, query results, samples, supporting documents
- **sampling_plan** (optional): population, sample size, methodology
- **tickmark_legend** (optional): definitions of tickmarks used
- **prior_year_workpaper** (optional): for roll-forward consistency
- **output_format** (optional): `markdown` (default), `xlsx` (typical for tests with sampling), `pdf` (for review)

## Standard workpaper structure

```
WORKPAPER REFERENCE: <reference number, e.g. C-100>
ENGAGEMENT: <name + period>
PREPARED BY: <name + date>
REVIEWED BY: <name + date>
TOPIC: <area, e.g. Revenue cycle — Test of controls>
OBJECTIVE: <single-sentence assertion / risk / control being addressed>

PROCEDURE
<Numbered steps performed>

SOURCE
<Origin of data — system, report, query, person providing>

POPULATION
<Definition + size>

SAMPLING METHODOLOGY (if applicable)
<Random / haphazard / stratified / judgmental; sample size + rationale>

WORK PERFORMED
<Detailed steps; for each sample item: identifying info + test result>

RESULTS
<Findings; exceptions identified>

EXCEPTIONS / FOLLOW-UP
<Per exception: nature, root cause, materiality, disposition>

CONCLUSION
<Whether control / assertion is supported; basis>

TICKMARKS LEGEND
<Symbol → meaning>

CROSS-REFERENCES
<Up to: lead schedule; Down to: detailed support; Lateral: related workpapers>
```

## Workpaper types

### Walkthrough / process narrative
- Document a process end-to-end with one transaction
- Identify each step + control + IT system + person
- Identify control points (preventive / detective)
- Identify "what could go wrong" at each step (risks)
- Map controls to risks

### Risk assessment
- Identify financial statement assertions in scope
- Identify "what could go wrong"
- Assess inherent risk, control risk
- Conclude on risk of material misstatement
- Drive scope of further procedures

### Test of controls (SOX, ICFR)
- Identify control being tested
- Sample population
- Sample size per organization standards (typically 25 for daily controls; 5 for monthly; 2 for quarterly)
- For each sample: control evidence preserved
- Disposition (pass / exception)
- Conclude on operating effectiveness

### Substantive testing
- Test of detail: confirm balances, recalculate, vouch to source
- Analytical: develop expectation, compare to actual, investigate variance
- Threshold: tolerable misstatement; investigate above threshold

### Confirmation
- External confirmations (bank, AR, AP, legal counsel)
- Track sent / received / exceptions

## Workflow

1. **Identify the assertion / control / risk** the workpaper supports
2. **State the procedure clearly** — what was done, in what order
3. **Document the source** with enough detail to be reproducible
4. **For sampling**:
   - Document population (description, count, source system query)
   - Document sampling methodology
   - Document sample size + rationale
   - Document selection method (random seed, stratification basis)
   - Identify each sample item by canonical identifier
5. **Perform tests** — document each test step + result + evidence preserved
6. **Tickmarks** — symbols indicating test performed (e.g. ✓ = agreed to source; P = posted to ledger; X = exception)
7. **Exceptions**:
   - Describe nature
   - Trace to root cause where possible
   - Assess materiality
   - Disposition (further work / report / aggregate)
8. **Conclusion**:
   - State whether procedure achieved objective
   - Conclude on assertion / control
   - Note any limitations
9. **Cross-reference**:
   - Up to lead schedule + audit program step
   - Down to detail support
   - Lateral to related workpapers
10. **Review readiness** — workpaper should be self-contained for a reviewer who didn't perform the work
11. **Retention** — workpapers are part of audit file; retain per standard (typically 7 years US SOX; varies)

## Output contract

```json
{
  "workpaper_ref": "C-200.3",
  "engagement": {"name": "Acme Inc — FY2025 ICFR", "period": "12 months ended 2025-12-31", "standard": "PCAOB AS 2201"},
  "prepared_by": {"name": "Auditor", "date": "2026-05-22"},
  "topic": "Revenue cycle — Sales order approval control",
  "objective": "Test the operating effectiveness of the control that all sales orders > $50K require approval by the Sales VP or designee prior to processing",
  "control_id": "REV-04",
  "procedure": [
    "1. Obtain population of sales orders > $50K processed during the period from the SalesOrder system (Report SO-AUDIT-01)",
    "2. Validate completeness of population by reconciling to the GL revenue subsystem",
    "3. Select random sample of 25 orders using random seed 47891",
    "4. For each sample: obtain order documentation; verify approval signature from VP Sales or named designee dated prior to order acceptance",
    "5. Document any exceptions and follow up on cause"
  ],
  "source": {
    "system": "SalesOrder",
    "report": "SO-AUDIT-01",
    "query_executed": "2026-04-15",
    "population_size": 412,
    "reconciliation_to_gl": "Agreed to GL revenue subsystem 4400 within $0.04 (rounding)"
  },
  "sampling": {
    "method": "Random",
    "sample_size": 25,
    "size_rationale": "Per firm guideline for daily-frequency controls at high risk",
    "seed": 47891,
    "stratification": "None"
  },
  "results": {
    "exceptions": [
      {
        "sample_item": "SO-2025-08412",
        "exception": "Approved by Sales Director, not VP Sales or named designee; delegation not documented",
        "root_cause": "VP on leave; delegation form not on file",
        "materiality": "Single instance; $62K; below tolerable",
        "disposition": "Aggregated with other deviations for evaluation",
        "remediation_recommendation": "Maintain documented delegation log"
      }
    ],
    "deviation_rate": "1 of 25 = 4%",
    "tolerable_rate": "5%"
  },
  "tickmarks": {
    "✓": "Agreed signature to authorized approver list",
    "P": "Confirmed order processed in system after approval date",
    "X": "Exception (see exceptions list)"
  },
  "conclusion": "Control operated effectively for the period; one isolated exception below tolerable rate; recommend management implement documented delegation logging",
  "cross_refs": {
    "up": "Lead schedule C-200; Audit program step 4.2",
    "down": "Detail support — sample documents at SO-200.3.1 through SO-200.3.25",
    "lateral": "C-200.4 (Sales order pricing control); C-200.5 (Customer credit check control)"
  },
  "review_status": "Prepared; pending review",
  "disclaimers": ["Draft workpaper; final review and sign-off by engagement partner / lead auditor."]
}
```

## Edge cases & failure modes

- **Population completeness** — most overlooked step; failing it invalidates the test
- **Reperformance vs inspection** — different evidence strength; document which
- **Sampling that's not random** when documented as random — methodological flaw
- **Tickmarks undefined** — workpaper unreadable for reviewer
- **Conclusions stronger than evidence** — calibrate language
- **Cross-references that don't resolve** — broken trail; reviewer can't validate
- **Date inconsistencies** — control evidence dated AFTER population query — sequencing error
- **Identity of sampler** — clear chain of who did what
- **Auto-generated lookups** — workpaper relies on system report; report logic must be tested
- **Roll-forward laziness** — copying prior-year workpaper without testing current year
- **Privileged material** — work product / attorney-client; restrict distribution
- **Independence** — workpapers should not reflect inappropriate management influence
- **Standards alignment** — PCAOB vs IIA vs ISA differ in requirements; align to engagement standard
- **Compliance audit** vs ICFR vs Financial Statement audit — different objectives, different documentation
- **Retention period** — varies by standard; PCAOB 7 years; check for engagement

## Disclaimers

- Drafts; final workpaper is the auditor's; partner / lead sign-off required
- Not professional auditing or accounting advice
- Subject to standards of the relevant audit framework (PCAOB / AICPA / IIA / ISA / industry-specific)
- Workpapers retained per regulatory requirement (7 years US SOX; varies); preserve audit trail

## Related skills

- [[audit-compliance]] — for control framework mapping
- [[analyze-spreadsheet]] — for population analysis and sampling
- [[extract-data]] — for source-data extraction from systems
- [[verify-claims]] — for spot-checking evidence to source
- [[read-pdf]] / [[read-docx]] — to ingest supporting documents
- [[write-memo]] — for audit findings communicated to management
