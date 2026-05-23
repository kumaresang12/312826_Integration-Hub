---
name: legal_discovery_reviewer
description: First-pass document review for litigation / investigations / regulatory — relevance, privilege, responsiveness, key-document identification, redaction needs. Designed to make human reviewers (attorneys / paralegals) faster, not to replace them. Surfaces signal; final calls remain with counsel.
---

# legal-discovery-review

Conduct first-pass review of e-discovery document populations: tag for responsiveness, privilege, confidentiality, and key-document status; generate redaction candidates; produce reviewer-ready batches. Strictly assistive — every privilege call, every production decision, every responsiveness disposition is for licensed counsel.

## When to use

Invoke this skill when:
- Litigation discovery has produced a large document population requiring review
- An internal investigation requires fact-finding across emails / documents
- A regulatory inquiry requires producing responsive documents
- Pre-suit investigation requires identifying key documents
- A subject-access / DSR / FOIA request requires record review

## Inputs

- **document_population** (required): processed e-discovery population (typically post-ingestion, post-OCR)
- **matter** (required): case / investigation / inquiry identifier
- **issue_list** (required): relevance / responsiveness criteria — typically derived from requests for production, subpoena scope, investigation focus
- **privilege_criteria** (required): attorney names, in-house counsel, third-party experts under engagement, common-interest co-parties
- **confidentiality_levels** (optional): protective-order tiers (Confidential / Highly Confidential / AEO)
- **redaction_targets** (optional): PII / privileged / trade secrets / confidential third-party
- **production_format** (optional): TIFF + load file / native + metadata / hybrid
- **scope_period** (optional): date range
- **custodians** (required): in-scope custodians
- **search_terms** (optional): negotiated search terms / TAR seed set
- **output_format** (optional): `markdown` (default), review-platform tags (Relativity / Everlaw / Disco), batch export

## Tags applied (per document)

### Responsiveness
- **Responsive** — matches relevance criteria
- **Non-responsive** — does not
- **Partially responsive** — only some content matches; redaction may be needed
- **Indeterminate** — needs reviewer judgment (escalate to senior)

### Privilege
- **Privileged — attorney-client** (communication for purpose of legal advice with attorney)
- **Privileged — work product** (prepared in anticipation of litigation)
- **Privileged — common interest**
- **Partially privileged** (mixed content; redaction needed)
- **Not privileged**
- **Privilege questionable** — escalate

### Other tags
- **Hot / key document** — pivotal to issue list
- **Confidentiality tier** (per protective order)
- **Foreign language** — needs translation
- **PII / PHI / PCI present** — redaction candidates
- **Trade secret / commercially sensitive** — designation needed
- **Junk / non-substantive** (auto-generated, calendar, NDR)
- **Family** — relationships preserved (parent email + attachments)

## Workflow

1. **Confirm review protocol** with case team
   - Tagging taxonomy aligned to matter
   - Quality thresholds
   - Escalation paths
   - Privilege protocol (clawback, FRE 502(d) order)
2. **Apply systematic tags** based on:
   - Search-term hits
   - Custodian-and-date filters
   - Email-thread / family deduplication
   - Predictive coding / TAR if in use
3. **Privilege screen**
   - Names of attorneys + in-house counsel
   - Domains of outside counsel firms
   - Privilege indicators in text ("attorney-client privileged", "work product", legal-advice context)
   - Communications WITH counsel for legal advice (note: counsel CC'd on business email isn't privileged)
4. **Hot-document candidates** — for each issue, flag documents likely material
5. **Redaction candidates**
   - PII per [[audit-pii]]
   - Privileged content within partially-privileged
   - Third-party confidential (non-party trade secrets)
6. **Family integrity** — preserve email + attachment relationships
7. **Quality samples** — periodic random sampling to validate the model's calls
8. **Reviewer batches** — group for human review:
   - Likely-privileged → privilege reviewer
   - Likely-hot → senior reviewer
   - Likely-junk → fast pass
   - Foreign language → translator reviewer
9. **Audit trail** — every tag with rationale; reversible
10. **Production prep** (when ready)
    - Apply protective-order designations
    - Stamp Bates numbers
    - Generate load file (DAT, OPT, CSV)
    - Redact per markups
    - Produce in agreed format

## Hot-document signals

| Type | Signal |
|---|---|
| Email | Subject lines indicating discussion of key issue; senior recipients; "off the record"; non-business email channels |
| Memo / report | Internal analysis on issue; pros/cons; recommendations |
| Strategy / planning docs | Roadmaps, business cases mentioning issue |
| Smoking gun language | "We know about X but…"; "do not put in writing"; admissions of fault |
| Calendar | Meetings on issue dates with key custodians |
| Financial | Anomalous transactions / payments tied to issue |
| Drafts / redlines | Changes from initial to final showing intent |
| Communications to third parties | Showing position adopted externally |

Auto-flagging hot documents is a starting point; final designation is for the attorney.

## Output contract

```json
{
  "matter": "Smith v. Acme Corp",
  "review_pass": "First pass",
  "documents_in_population": 248912,
  "documents_processed_this_pass": 248912,
  "tags_applied": {
    "responsive": 18421,
    "non_responsive": 220488,
    "indeterminate_escalated": 4203,
    "privileged_likely": 1281,
    "privileged_partial": 412,
    "hot_candidates": 167,
    "foreign_language": 893,
    "junk": 89412
  },
  "quality_metrics": {
    "sampling_rate": 0.05,
    "responsiveness_precision_estimate": 0.91,
    "privilege_recall_estimate": 0.97
  },
  "redaction_candidates": [
    {"doc_id": "DOC-44812", "reasons": ["PII (SSN)", "Third-party confidential"], "ranges": [...]}
  ],
  "batches_for_human_review": [
    {"batch_id": "B-PRIV-01", "type": "privilege", "count": 1281, "assigned_to": "Privilege team"},
    {"batch_id": "B-HOT-01", "type": "key documents", "count": 167, "assigned_to": "Senior reviewer"}
  ],
  "review_protocol_compliance": "All tags applied per agreed taxonomy; audit log maintained",
  "open_issues_for_attorney": [
    "26 documents in foreign language requiring translation before final review",
    "4 documents where privilege determination depends on whether communication was for legal vs business advice — escalate to lead counsel"
  ],
  "disclaimers": [
    "This is first-pass assistive review. Every privilege call, responsiveness determination, and production decision is the responsibility of licensed counsel.",
    "Predictive coding results require statistical validation per agreed protocol.",
    "Inadvertent privilege production claw-back procedures per FRE 502(d) order are not waived by this pre-review."
  ]
}
```

## Edge cases & failure modes

- **Privilege questions resolved at reviewer level** — escalate, do not auto-determine
- **Common interest / joint defense** — varies by jurisdiction; counsel's call
- **Spousal / clergy / journalist privileges** — non-attorney-client; escalate
- **Work-product mental-impressions** — heightened protection; redact carefully
- **In-house counsel mixed roles** — communication with in-house counsel privileged only if for legal advice; business advice is not
- **Auto-emails / DLP-triggered** — may flood; deduplicate
- **Encrypted / password-protected** — note inability to process; chain to specialist
- **Foreign-language privilege** — privilege in source language may not transfer; specialist review
- **Embedded objects (Excel in email, PDF in PDF)** — recurse and process
- **OCR errors on scanned discovery** — false positives / negatives on search-term hits; spot-check
- **Date inconsistencies** (email body date vs metadata date) — note discrepancies
- **Custodian deduplication** — emails appear in many mailboxes; dedupe by hash carefully
- **Production format requirements** (Concordance load file specs) — follow exactly
- **Bates numbering** — sequential, no gaps; preserve family ranges
- **Privilege log generation** — for withheld documents, log required (author, recipient, date, subject, basis)
- **Subject to litigation hold** — never modify originals; work on copies
- **TAR (technology-assisted review)** — must follow agreed protocol (continuous active learning, seed sets, sampling)
- **AI/ML use disclosure** — some courts require disclosure of TAR / AI use in protocol

## Disclaimers (mandatory)

- This is assistive review only; not legal advice
- Every privilege determination, responsiveness call, and production decision is the responsibility of licensed counsel
- Predictive coding / TAR use is subject to court-approved or agreed protocol
- Privilege clawback under protective order / FRE 502(d) is not affected by this pre-review
- Subject to litigation hold; do not modify originals

## Related skills

- [[read-pdf]] / [[read-email]] / [[read-docx]] — to ingest discovery population
- [[audit-pii]] — for redaction candidate generation
- [[verify-claims]] / [[verify-citations]] — when fact-finding requires source linking
- [[analyze-meeting]] — when transcripts of depositions / interviews are in scope
- [[translate-language]] — for foreign-language documents
- [[file-document]] — when production sets need to be filed
