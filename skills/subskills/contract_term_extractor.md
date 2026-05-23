---
name: contract_term_extractor
description: Extract terms, obligations, risks, and red flags from contracts — MSAs, SOWs, NDAs, licenses, employment agreements, leases, vendor contracts. Produces a structured digest (parties, term, fees, IP, liability, termination, etc.), flags missing or unusual clauses, and surfaces deviations from playbook standards. Not legal advice.
---

# analyze-contract

Read a contract and surface its operative terms, obligations, and risks in a structured, reviewable form. Designed to accelerate legal review — not replace it. Outputs flag what a human reviewer should focus on.

## When to use

Invoke this skill when:
- The user supplies a contract document (NDA, MSA, SOW, license, lease, employment, supplier, partnership, ToS/EULA)
- The user asks to "review", "summarize the terms", "flag risks", "extract obligations", "compare to our playbook", or "diff against a prior version"
- Procurement, sales, or legal needs a quick read on what's in a counterparty draft

Always pair output with a disclaimer that this is not legal advice and recommend qualified counsel for execution-critical decisions.

## Inputs

- **document** (required): contract file (PDF/DOCX) or pasted text; route binary files through [[read-pdf]] / [[read-docx]] first
- **contract_type** (optional): `nda`, `msa`, `sow`, `license`, `employment`, `lease`, `supplier`, `saas`, `dpa`, `partnership`, `tos`, `loi`, `custom`
- **role** (required): which side the user represents — `customer`, `vendor`, `licensor`, `licensee`, `employer`, `employee`, `landlord`, `tenant`
- **playbook** (optional): user's standard positions / red lines (e.g. "liability cap = 12 months fees", "no auto-renew without notice")
- **prior_version** (optional): previous draft to diff against (markup view)
- **jurisdiction** (optional): governing law / venue hints
- **output_format** (optional): `markdown` (default), `json`, `docx` (with comments), `redline`

## Extraction targets

1. **Parties & signatories** — legal entities, place of incorporation, signing authority
2. **Effective date & term** — start, end, initial term, renewal mechanism, notice requirements
3. **Scope / subject matter** — services, deliverables, products, licensed rights
4. **Fees & payment** — amounts, currency, schedule, late fees, taxes, expense reimbursement, true-up
5. **Obligations** — what each party must do, by when, to what standard (SLAs, performance criteria)
6. **IP ownership & licenses**
   - Background IP (each party's pre-existing)
   - Foreground IP (work product) — who owns, license grant, scope, sublicense rights
   - Open source obligations
   - Feedback / improvements
7. **Confidentiality** — definition, term, exclusions, return/destruction, residuals
8. **Data protection / privacy** — DPA reference, sub-processors, breach notification, data residency, GDPR/CCPA/HIPAA/etc.
9. **Warranties & disclaimers** — express, implied (disclaimed?), workmanship, third-party
10. **Indemnification** — who indemnifies whom, for what, carve-outs, control of defense, settlement consent
11. **Limitation of liability**
    - Cap amount (e.g. 12 months fees, $X)
    - Cap type (per claim / aggregate)
    - Excluded damages (indirect, consequential, lost profits)
    - Super-cap / unlimited buckets (IP indemnity, breach of confidentiality, gross negligence)
12. **Insurance** — required types, minimum limits, AI endorsement, certificate delivery
13. **Termination** — for convenience, for cause, cure periods, effects of termination, survival
14. **Assignment & change of control** — consent required? Permitted to affiliates? Acceleration?
15. **Governing law & dispute resolution** — venue, courts, arbitration (forum, rules, seat), class waiver, equitable relief
16. **Boilerplate** — notices, force majeure, severability, entire agreement, no waiver, counterparts, e-sig
17. **Renewal & price escalation** — auto-renew, price increase formula, opt-out window
18. **Audit rights** — frequency, notice, scope, cost-shifting
19. **Most-favored-nation / MFN** clauses
20. **Non-solicit / non-compete** — scope, duration, geography, exclusions
21. **Publicity / use of name & logo** — consent required?
22. **Service levels** — uptime, response time, credits, exclusions, sole remedy?
23. **Export controls & sanctions** — compliance reps
24. **Anti-corruption / FCPA / UKBA** reps

## Workflow

1. **Ingest cleanly**
   - Route PDF/DOCX through the appropriate read skill
   - Preserve clause numbering and cross-references (e.g. "subject to Section 8.3")
   - For scanned PDFs, OCR via [[read-image]]; flag accuracy concerns

2. **Build the clause map**
   - Detect the document's structure (TOC, section headings, defined terms, exhibits/schedules)
   - Extract the defined terms glossary first — many obligations turn on definitions ("Confidential Information", "Services", "Affiliate", "Change of Control")
   - Map each section heading to a standard clause type from the extraction targets above

3. **Extract terms section by section**
   - For each clause type, extract the operative language verbatim plus a one-sentence plain-English summary
   - Preserve clause numbering for citations
   - Cross-reference exhibits and schedules; do not analyze the contract without them

4. **Apply role-appropriate lens**
   - Same clause is risk vs. protection depending on which side you're on
   - As **customer/licensee/tenant**: liability cap on vendor protects them, hurts you; warranty disclaimer favors them
   - As **vendor/licensor/landlord**: opposite
   - Flag asymmetric clauses (one-sided indemnity, one-sided termination for convenience)

5. **Risk scoring**
   - For each clause, assign: severity (Low / Medium / High / Critical) and rationale
   - Critical examples: uncapped liability, IP transfer of pre-existing IP, auto-renew with no notice, perpetual license without payment, broad non-compete
   - Surface the top 5–10 risks in a separate "red flags" section

6. **Playbook comparison (if provided)**
   - For each playbook position, find the contract's position and mark `aligned` / `deviation_minor` / `deviation_material` / `missing`
   - Propose redline language for material deviations

7. **Missing clause check**
   - Standard clauses that SHOULD be in this contract type but aren't
   - Examples: SaaS contract missing DPA reference; MSA missing IP ownership clause; employment missing IP assignment; license missing audit rights

8. **Defined-term consistency check**
   - Every defined term used has a definition
   - No defined term has conflicting language across sections
   - "Services" in body matches "Services" in exhibit
   - Capitalized terms not in the definitions list — surface as ambiguities

9. **Cross-reference integrity**
   - "Section 8.3" actually exists
   - "Exhibit A" is attached
   - Hyperlinks resolve

10. **Diff against prior version (if provided)**
    - Section-level diff with severity tagging
    - Flag deletions that remove protections; flag additions that create obligations

11. **Output**
    - Structured summary (top of document) → red flags → clause-by-clause extraction → playbook deviations → missing clauses → recommendations → disclaimers
    - For redlines, emit DOCX with tracked changes via `python-docx` or pandoc

## Red flags by category (common examples)

| Category | Red flag pattern |
|---|---|
| Liability | Uncapped liability; cap < 12 months fees; no super-caps; lost profits not excluded |
| IP | Vendor takes ownership of customer data/feedback; broad "improvements" assignment; perpetual royalty-free license without payment |
| Indemnity | One-sided IP indemnity with no reciprocal; no cap on indemnity (intentional carve-out is OK); no control of defense |
| Termination | No termination for convenience by either side; long cure periods (>90d); no termination on insolvency |
| Renewal | Auto-renew with <60d opt-out window; price escalation tied to "vendor's then-current price list" |
| Confidentiality | No exclusions (publicly known, independently developed); perpetual confidentiality on routine business info |
| Data | No DPA; no breach notification SLA; sub-processors with no notice/consent; data residency unspecified |
| Assignment | Free assignment by counterparty including change of control; no consent required |
| Disputes | Forum favorable only to counterparty; class waiver coupled with no class arbitration; binding arbitration with no equitable relief carve-out |
| Warranties | All warranties disclaimed including basic workmanship; no SLA with credits |
| Non-compete | Overly broad scope / geography / duration (often unenforceable in some jurisdictions) |

## Output contract

```json
{
  "document": {"title": "...", "type": "msa", "parties": ["...", "..."], "effective_date": "...", "term": "..."},
  "role": "customer",
  "summary": "...",
  "key_terms": {
    "fees": {...}, "term": {...}, "ip": {...}, "liability": {...}, "termination": {...}, "..." : {}
  },
  "red_flags": [
    {"severity": "Critical", "clause_ref": "8.2", "issue": "Uncapped liability for breach of confidentiality", "rationale": "...", "suggested_redline": "..."}
  ],
  "playbook_comparison": [
    {"playbook_item": "Liability cap = 12 months fees", "contract_position": "$50K cap", "status": "deviation_material", "redline": "..."}
  ],
  "missing_clauses": ["DPA reference", "Sub-processor notification"],
  "ambiguities": ["'Affiliate' defined twice with different scope"],
  "cross_ref_issues": ["Section 12.4 referenced but does not exist"],
  "recommendations": ["Negotiate liability cap up", "Add audit rights", "Request DPA"],
  "disclaimer": "This analysis is not legal advice; consult qualified counsel before executing."
}
```

## Edge cases & failure modes

- **Foreign-language contract** — translate first (preserving legal terms), but recommend native-language counsel for final review
- **Hand-marked / scanned with markups** — OCR via [[read-image]]; flag low-confidence regions; note any handwritten edits
- **Click-through ToS / EULA (online)** — fetch via [[read-webpage]]; capture URL and snapshot date (ToS change frequently)
- **References to external documents** (incorporated by reference) — flag and ask user for them; do not analyze without
- **Conflicting clauses** (e.g. liability cap in body conflicts with exhibit) — flag explicitly; suggest order-of-precedence clause
- **Highly bespoke / non-standard** — call out as bespoke; recommend specialist review
- **Regulated industries** (healthcare, finance, government) — flag regulatory clauses that may need compliance team input
- **Cross-border** — flag governing law issues, data export, sanctions
- **Privileged content** — apply privilege markings; restrict distribution
- **Older documents that may have been superseded** — confirm with user this is the operative version

## Disclaimers (always include)

- This analysis is generated and may contain errors
- Not legal advice; consult qualified counsel
- Don't rely on this for execution decisions without human legal review
- Statutory and case-law context not applied — jurisdiction-specific risk may be missed

## Related skills

- [[read-pdf]] / [[read-docx]] — to ingest the document
- [[analyze-rfp]] — when the document is an RFP not a contract (use that instead)
- [[write-memo]] — to produce an internal recommendation memo on whether to sign
- [[write-email]] — to communicate redlines to counterparty
