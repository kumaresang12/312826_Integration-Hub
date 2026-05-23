---
name: pii_auditor
description: Find PII (personal data, PHI, financial identifiers, secrets) in documents and datasets — names, contacts, government IDs, payment data, health info, credentials, IP addresses. Produces a redaction map and recommended actions. Use before sharing externally, before training data prep, in privacy reviews, and during incident scope assessment.
---

# audit-pii

Scan documents and datasets for personal data, sensitive personal data (PHI, financial, government ID, credentials, biometric), and operational secrets. Produce a finding-by-finding register with location, category, severity, and recommended action (redact, mask, tokenize, encrypt, allow with justification).

## When to use

Invoke this skill when:
- A document is about to be shared externally / publicly
- A dataset is being prepared for training / analytics / vendor exchange
- A breach scope assessment needs to know what data was exposed
- A privacy review is required before launch
- A subject access request (DSR) needs scoping
- Open-source code is being released and may have embedded secrets
- An evidence package is going to litigation discovery

## Inputs

- **target** (required): file(s), folder, dataset, or text
- **scope** (optional): PII / PHI / PCI / secrets / all (default = all)
- **jurisdictions** (optional): drives what counts (e.g. EU broad personal data vs. US sectoral)
- **format** (optional): structured (CSV / DB) or unstructured (docs / emails / code)
- **action_policy** (optional): redact / mask / tokenize / drop / flag-only
- **allowlist** (optional): values that look like PII but are public / non-personal (e.g. published exec emails)
- **output_format** (optional): `markdown` (default), `xlsx`, `redaction_map`, `redacted_document`

## Categories detected

### Identity
- Full names (especially with other identifiers)
- Initials in combination with role / context
- Usernames / handles
- Profile photos / images (face detection)
- Voice recordings (voice prints)

### Direct identifiers
- National ID: SSN (US), NIN (UK), Aadhaar (IN), CPF (BR), national insurance, etc.
- Passport / driver's license numbers
- Tax IDs (TIN, EIN, PAN)
- Patient / member IDs
- Employee IDs (depends on context)

### Contact
- Email addresses
- Phone numbers (various formats)
- Postal addresses (street level)
- Geolocation (precise lat/long)

### Financial (PCI / fin)
- Credit card / debit card numbers (PAN)
- CVV / CVC
- Bank account numbers (incl. IBAN, ABA, sort code)
- SWIFT / BIC
- Wallet addresses (crypto)

### Health (PHI under HIPAA + similar)
- Diagnoses, treatments, medications
- Patient identifiers + medical context
- Insurance member IDs + health-context
- Genetic information

### Sensitive personal data (special category under GDPR)
- Racial / ethnic origin
- Political opinions
- Religious / philosophical beliefs
- Trade union membership
- Health / sex life / orientation
- Biometric / genetic
- Children's data

### Credentials & secrets
- Passwords
- API keys
- Tokens (JWT, OAuth, AWS keys, GitHub PAT)
- Private keys (PEM, SSH)
- Connection strings (with creds)
- Internal hostnames / URLs (network info)

### Operational sensitive
- Internal IP addresses
- MAC addresses
- Device IDs
- Source code with proprietary algorithms
- Internal pricing / contracts (often confidential not PII)

## Detection approach

1. **Pattern matching (regex)** — high precision for structured items (credit card with Luhn check, IBAN with checksum, US SSN format, etc.)
2. **Named entity recognition (NER)** — for names, organizations, locations in unstructured text
3. **Context windowing** — name alone may not be PII; name + email + role is
4. **Format-aware**:
   - CSV / DB: column inference (column named "ssn" or values matching SSN pattern)
   - PDF / DOCX: layout-aware extraction; tables vs body
   - Code: token / variable names + literal strings
   - Email / chat: header + body + attachments
5. **Image / OCR**: faces, screenshots with visible PII
6. **Audio**: speech recognition + spoken identifiers (use [[read-audio]])
7. **Validation** — checksums (Luhn for cards, ABN check digits, SSN structural rules) reduce false positives

## Workflow

1. **Confirm scope** — what's "PII" depends on jurisdiction (EU is broad; US is sectoral)
2. **Profile target**
   - For datasets: column-by-column scan
   - For documents: content scan with location capture
   - For code: secret scanning + comments + tests
3. **Run pattern detectors** (high precision)
4. **Run NER for unstructured** content
5. **Contextualize candidates** — name in a directory page is intentional; name in support ticket may be incidental
6. **Validate** with checksums / format rules where possible
7. **Classify each finding**:
   - Category (from taxonomy)
   - Severity (low / medium / high — based on sensitivity + identifiability)
   - Confidence (true positive likelihood)
   - Location (page / line / cell / file)
   - Sample (masked snippet)
8. **Recommend action per finding**:
   - **Redact** (remove) — for share / external use
   - **Mask** (partial) — for support / readability (e.g. ****-****-****-1234)
   - **Tokenize** — replace with referenced token (preserve referential integrity for analytics)
   - **Encrypt** — at rest / in transit policy
   - **Drop column / field** — for datasets, when not needed downstream
   - **Allow with justification** — known legitimate (e.g. exec emails published on website)
9. **Generate redaction artifacts**
   - Redacted copy of document with annotations
   - Redaction map (original → replacement)
   - Audit log (what was found, what was done)
10. **Output**:
    - Finding register
    - Redacted output (per action policy)
    - Recommendations for upstream (e.g. "Column X never needed; consider removing from extract")
    - Disclaimer + recommended human review

## Severity ranking

| Category | Severity baseline |
|---|---|
| Direct identifier (SSN, passport) alone | High |
| Name + DOB + address | High |
| Health + identifier | High (PHI) |
| Financial (PAN) | High (PCI scope) |
| Credential / secret | Critical (immediate remediation) |
| Special category (GDPR Art. 9) | High |
| Children's data | High |
| Email alone | Medium |
| Public exec email on org website | Low (allowlist-eligible) |
| Name alone in public context | Low |
| Internal IP / hostname | Medium (depends on share scope) |

## Output contract

```json
{
  "target": {"type": "documents_folder", "files_scanned": 247, "size_mb": 84},
  "scope": ["pii", "phi", "pci", "secrets"],
  "summary": {
    "total_findings": 412,
    "critical": 3,
    "high": 58,
    "medium": 192,
    "low": 159,
    "files_with_findings": 134
  },
  "findings": [
    {
      "id": "F-001",
      "file": "support_tickets_2026.csv",
      "location": {"row": 4827, "column": "body"},
      "category": "direct_identifier",
      "subtype": "SSN",
      "severity": "high",
      "confidence": "high (Luhn passed)",
      "sample": "ssn ****-**-6789",
      "recommended_action": "redact",
      "rationale": "SSN in free-text ticket body; customer may have shared inadvertently"
    },
    {
      "id": "F-002",
      "file": "deploy_scripts/sync.py",
      "location": {"line": 23},
      "category": "credential",
      "subtype": "AWS access key",
      "severity": "critical",
      "confidence": "high",
      "sample": "AKIA****",
      "recommended_action": "rotate_immediately_and_remove",
      "rationale": "Embedded AWS access key in source code"
    }
  ],
  "actions_taken": {
    "redacted_files": 134,
    "secrets_flagged_for_rotation": 3,
    "redaction_map_path": "redaction_map.json"
  },
  "recommendations": [
    "Implement upstream: remove `body` column from CSV extract; PII not needed for downstream",
    "Rotate the 3 critical credentials immediately and re-scan",
    "Add pre-commit secret scanning to source repo"
  ],
  "limits": [
    "OCR of image-embedded text not performed; recommend [[read-image]] pass on PDFs with scanned content",
    "Audio / video not in scope"
  ]
}
```

## Edge cases & failure modes

- **False positives** — strings that match patterns but aren't real (test data, fake numbers); validate where possible; flag with confidence
- **False negatives** — obfuscated PII (`john dot doe at example dot com`), names in non-Latin scripts, less common formats; multi-pass with different detectors
- **Context-dependent PII** — same name is PII in HR context, not PII in author byline; consider context
- **Synthetic / fake data** — test fixtures often contain realistic-looking PII; allowlist appropriately
- **Aggregated data** — small-N segmentation can re-identify; flag low-N cells
- **K-anonymity / re-identification risk** — beyond direct identifiers; consider quasi-identifiers (date + zip + age)
- **Inference attacks** — combining low-severity fields can re-identify; consider as group
- **Cross-jurisdictional** — what's PII in EU may not be in US (and vice versa)
- **Encryption / hashes** — should be obvious; verify they're not reversible (rainbow tables for unsalted hashes)
- **Translations** — names in other scripts; NER models vary by language
- **Image content** — faces, license plates, screenshots with PII; OCR / vision needed
- **Audio / video** — out of scope here; route to [[read-audio]] / [[read-video]]
- **Legitimate retention** — some PII is required by law to retain (tax records, etc.); allow with justification
- **Privilege / legal hold** — do not modify documents under legal hold without legal sign-off

## Disclaimers

- Detection is best-effort; not a substitute for human privacy review for high-stakes share
- Pattern matching has both false positives and negatives
- Jurisdiction-specific privacy law may impose additional requirements
- For credentials / secrets found: rotate immediately, do not just redact

## Related skills

- [[audit-compliance]] — broader compliance checks beyond PII
- [[read-pdf]] / [[read-docx]] / [[read-image]] — to ingest content for scanning
- [[analyze-policy]] — to map findings to specific regulatory requirements
- [[communicate-crisis]] — when audit finds material exposure
- [[clean-data]] — for sanitizing datasets post-audit
