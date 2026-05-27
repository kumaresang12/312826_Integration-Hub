---
name: rfp_analyzer
description: Decompose RFPs (or RFIs/RFQs) into a structured requirements matrix — mandatory vs. preferred, evaluation criteria, format/format requirements, deadlines, and Q&A obligations. Use when the user supplies an RFP document and needs to plan a bid response. Produces a compliance matrix that drives [[write-proposal]].
---

# analyze-rfp

Read an RFP (Request for Proposal), RFI (Information), or RFQ (Quote) and produce a structured plan for responding: requirement-by-requirement compliance matrix, evaluation criteria weighting, mandatory format rules, key dates, and questions to ask the issuer. Output drives the proposal team.

## When to use

Invoke this skill when:
- The user supplies an RFP / RFI / RFQ / ITT (Invitation to Tender) / SOW request
- A bid/no-bid decision is needed
- A proposal team needs a compliance matrix before writing
- A win-theme strategy needs grounding in the evaluation criteria
- Multiple addenda / Q&A documents need reconciling against the base RFP

## Inputs

- **document** (required): RFP file(s) + addenda; route through [[read-pdf]] / [[read-docx]]
- **addenda** (optional): amendment documents, Q&A clarifications
- **role** (optional): `prime`, `sub`, `joint_venture`
- **organization_profile** (optional): capabilities, past performance, certifications — used for fit scoring
- **mode** (optional): `compliance_matrix` (default), `bid_no_bid`, `win_themes`, `clarification_questions`, `full`
- **output_format** (optional): `markdown` (default), `xlsx` (compliance matrix is naturally tabular), `json`

## Extraction targets

1. **Issuer & contract context**
   - Issuing organization, contracting officer, contract vehicle
   - Estimated contract value (if disclosed)
   - Period of performance / start date
   - Set-aside / small business / diversity requirements
   - Incumbent (if known)

2. **Procurement timeline (critical — extract first)**
   - RFP release date
   - Question submission deadline
   - Q&A response date
   - Proposal due date + time + timezone
   - Pre-proposal conference / site visit (mandatory?)
   - Oral presentations / demos
   - BAFO (Best and Final Offer) window
   - Award notification
   - Contract start

3. **Requirements (every "shall", "must", "will", "should", "may")**
   - Functional requirements
   - Technical requirements
   - Performance requirements (SLAs, KPIs)
   - Security / compliance requirements (SOC 2, ISO, FedRAMP, HIPAA, etc.)
   - Certification requirements (vendor + key personnel)
   - Past performance requirements
   - Insurance & bonding requirements
   - Geographic / on-site requirements

4. **Evaluation criteria**
   - Technical vs. price weighting
   - Sub-criteria and weights
   - Pass/fail vs. scored criteria
   - Best value vs. lowest price technically acceptable (LPTA)
   - Oral presentation weight

5. **Proposal format requirements**
   - Page limit (per volume? total?)
   - Font, margins, line spacing
   - Section structure & ordering
   - Required forms / attestations
   - Naming conventions
   - File format (PDF/Word) & size limits
   - Submission method (portal / email / sealed) + portal URL

6. **Pricing structure**
   - Fixed price / T&M / cost-plus / IDIQ
   - Pricing format requirements (CLIN structure, ODC, options)
   - Base + option years
   - Travel reimbursement policy
   - Currency, taxes

7. **Required attachments**
   - Reps & certs
   - Past performance citations (count + format)
   - Resumes (key personnel)
   - Financial statements
   - Insurance certificates
   - SAM.gov / supplier registration

8. **Contractual terms (look for "non-negotiable" language)**
   - T&Cs included or referenced
   - IP ownership
   - Liability / indemnity
   - Termination
   - Governing law

9. **Mandatory deal-breakers**
   - Threshold criteria (e.g. "must have $X in revenue", "must hold X clearance")
   - Geographic restrictions
   - Subcontracting restrictions

10. **Ambiguities & contradictions**
    - Internal inconsistencies in the RFP
    - Terms used but not defined
    - Conflicting requirements across sections

## Workflow

1. **Read end-to-end first**
   - Most RFPs have a base document + sections L (Instructions), M (Evaluation), C (SOW/PWS), J (Attachments)
   - Read in order: L → M → C → J — this maps "how to respond" → "how scored" → "what's needed"
   - Read all addenda; addenda override base document

2. **Extract timeline first**
   - Surface deadlines at the top of the output
   - Verify timezone for the submission deadline (most common cause of disqualification)

3. **Build the compliance matrix**
   - One row per requirement (every "shall", "must", numbered requirement, table cell)
   - Columns: Req ID | RFP Section | Requirement Text | Type (Shall/Should/May) | Category | Compliance (Y/Partial/N) | Notes | Proposal Section | Owner
   - Use the issuer's section/paragraph numbering — don't renumber
   - Cross-reference Section L instructions to Section M evaluation criteria to Section C scope; ensure every M criterion has a corresponding C requirement

4. **Tag every requirement**
   - **Mandatory** (shall, must, will, required) → must comply or lose
   - **Preferred** (should, encouraged, desired) → comply where possible
   - **Optional** (may, can) → comply if differentiating
   - **Informational** (background, context) → no response needed

5. **Map evaluation criteria to weight**
   - Build the evaluation crosswalk: criterion → weight → corresponding requirement(s)
   - Identify "go/no-go" gates (pass-fail criteria) vs. scored criteria
   - Compute notional max score per technical sub-area

6. **Identify ambiguities → clarification questions**
   - For every term used but not defined
   - For every requirement that can be read two ways
   - For every contradiction between sections or between RFP and addenda
   - For format requirements that are mutually exclusive
   - Draft questions in the format the issuer requires (often a structured table)
   - Respect the question-submission deadline — late questions usually don't get answered

7. **Bid/no-bid scoring (mode=`bid_no_bid`)**
   - Score against: fit (capability match), Pwin (incumbent? past performance? differentiators?), strategic value, opportunity cost, capacity to deliver, ROI
   - Recommend bid, no-bid, or bid-as-sub
   - Surface deal-breakers explicitly

8. **Win-theme analysis (mode=`win_themes`)**
   - From evaluation criteria + issuer's stated priorities, extract what they're buying for
   - Identify 3–5 themes that differentiate the bidder
   - Map each theme to specific RFP requirements where it can be evidenced

9. **Format compliance checklist**
   - Page count plan (allocate pages per section to the budget)
   - Required forms checklist
   - Reps & certs checklist
   - Submission day plan (portal access, file naming, contingency for portal failure)

10. **Output**
    - Top of document: deadlines, bid/no-bid recommendation, key risks
    - Compliance matrix (xlsx-friendly)
    - Evaluation crosswalk
    - Clarification questions
    - Win themes
    - Format requirements checklist
    - Proposal outline draft (Section L compliance)

## Compliance matrix template

| Req # | RFP Section | Requirement | Type | Category | Comply | Approach | Proposal § | Owner |
|---|---|---|---|---|---|---|---|---|
| R-1 | C.3.1.1 | Provide 24x7 monitoring with 15-min response | Shall | SLA | Y | NOC + on-call rotation | Vol I § 2.4 | Ops Lead |
| R-2 | C.3.1.2 | ISO 27001 certified | Shall | Certification | Y | Certificate attached as Exhibit C | Vol III App C | Compliance |
| R-3 | C.4.2 | Prior federal experience preferred | Should | Past Perf | Partial | 2 federal refs, 4 commercial | Vol II § 3 | Capture Mgr |

## Output contract

```json
{
  "issuer": {"name": "...", "contracting_officer": "...", "vehicle": "..."},
  "rfp_number": "...",
  "timeline": {
    "released": "2026-05-01",
    "questions_due": "2026-05-15T17:00-04:00",
    "qa_response_by": "2026-05-22",
    "proposal_due": "2026-06-15T14:00-04:00",
    "award_target": "2026-08-01"
  },
  "estimated_value": "...",
  "set_asides": [],
  "evaluation": {
    "method": "best_value",
    "criteria": [
      {"name": "Technical Approach", "weight": 0.40, "sub_criteria": [...]},
      {"name": "Past Performance", "weight": 0.25},
      {"name": "Management Plan", "weight": 0.15},
      {"name": "Price", "weight": 0.20}
    ]
  },
  "requirements": [
    {"id": "R-1", "rfp_ref": "C.3.1.1", "text": "...", "type": "shall", "category": "SLA", "compliance": "Y", "owner": "..."}
  ],
  "format_requirements": {
    "page_limit": {"technical": 50, "management": 20, "past_perf": 10, "price": "no limit"},
    "font": "Times New Roman 12pt",
    "margins": "1 inch all sides",
    "file_format": "PDF/A",
    "naming_convention": "[CompanyName]_[Vol].pdf",
    "submission": "SAM.gov portal"
  },
  "required_attachments": ["Reps & Certs", "3 past performance citations", "Key personnel resumes"],
  "deal_breakers": [],
  "ambiguities_and_questions": [
    {"rfp_ref": "C.3.4", "issue": "'Significant prior experience' not defined", "question": "How is 'significant prior experience' defined for evaluation under M.2.2?"}
  ],
  "win_themes": ["Proven federal delivery", "Lowest-risk transition", "Best technical depth"],
  "bid_recommendation": {"decision": "bid", "rationale": "...", "pwin_estimate": 0.35},
  "warnings": []
}
```

## Edge cases & failure modes

- **Government RFPs (federal/state/local)** — use FAR/DFARS/agency supplements; respect exact format; one missed cert can disqualify
- **EU public procurement** — different framework (OJEU, restricted/open procedures); ESPD requirements
- **Multi-volume RFPs** — track requirements that span volumes; never split a requirement awkwardly
- **Addenda contradicting base** — addenda win; capture the override explicitly
- **Q&A responses change requirements** — re-run the matrix after Q&A; the Q&A document is part of the RFP
- **RFP requires a specific response template** — use it; do not "improve" the structure
- **Page limits with strict counting rules** — confirm what counts (TOC? cover? appendices?); convert font/spacing rules to pages
- **Price separate from technical (sealed)** — never include pricing in technical volume
- **Oral presentation evaluated separately** — capture rules (length, who can present, slide limits)
- **Conflict of interest / OCI** — surface if user has relationships with the issuer or related work
- **Past performance citations format** — strict template usually mandated; get current references' permission
- **Joint venture / teaming** — track which partner owns which requirement; teaming agreement in place?
- **Foreign-language RFP** — translate but preserve original alongside; legal review on translation

## Disclaimers

- This analysis supports the proposal team; do not submit without a human compliance review
- Procurement rules vary by jurisdiction; this is not legal or procurement advice
- Always validate deadlines against the official RFP/portal — discrepancies favor the issuer

## Related skills

- [[read-pdf]] / [[read-docx]] — to ingest the RFP
- [[write-proposal]] — to draft the response from this matrix
- [[write-memo]] — for the internal bid/no-bid memo
- [[analyze-contract]] — when the RFP includes draft T&Cs to evaluate
