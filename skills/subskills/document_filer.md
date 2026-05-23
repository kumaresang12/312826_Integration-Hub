---
name: document_filer
description: File documents to SharePoint / OneDrive / Google Drive / Box / DMS with proper folder placement, naming, metadata, permissions, and version handling. Use to systematize knowledge: every important document lives in the right place with the right tags and access. Coordinates with [[extract-data]] for metadata derivation.
---

# file-document

Operational skill that places documents into the right location in document-management systems with proper naming, metadata, permissions, and version handling. Different from creating content — this skill handles the destination, structure, and access governance.

## When to use

Invoke this skill when:
- A finalized document needs to be filed for organizational record
- A bulk of documents needs categorization and storage
- A document needs to be replaced (new version of existing)
- Document permissions need to be set as part of filing
- A document needs metadata enrichment (project code, classification, retention)
- Records-retention obligations require structured filing

## Inputs

- **system** (required): `sharepoint`, `onedrive`, `gdrive`, `box`, `dropbox_business`, `confluence`, `notion`, `custom_dms`
- **source_files** (required): paths / IDs of files to file
- **destination** (required): site / library / folder path
- **naming_convention** (optional): e.g. `<project>_<doctype>_<YYYY-MM-DD>_v<version>.ext`
- **metadata** (optional): properties / labels / tags — e.g. project, doc type, classification, retention
- **permissions** (optional): explicit grants — readers / editors / owners
- **classification** (optional): public / internal / confidential / restricted
- **retention_policy** (optional): label that drives retention
- **versioning** (optional): replace / new-version / preserve-prior
- **conflict_policy** (optional): error / rename / overwrite
- **dry_run** (default true on first call)
- **output**: filed location URLs + metadata applied

## Standard structure

Most orgs benefit from a folder taxonomy by:
- **Function** (Sales / Engineering / Legal / HR)
- **Project / Account / Initiative**
- **Document type** (Contract / Proposal / Report / Meeting Notes / Specification)
- **Date / Period**

Combined naming convention example:
`<Function>/<Project>/<DocType>/<Project>_<DocType>_<YYYY-MM-DD>_v<n>.<ext>`

Example: `Legal/Acme MSA/Contracts/AcmeMSA_Executed_2026-05-22_v3.pdf`

## Metadata patterns

| Field | Purpose |
|---|---|
| Project / Account ID | Cross-reference to CRM / project mgmt |
| Document type | Contract / proposal / spec / report / minutes |
| Author / owner | Accountability + retention |
| Effective date | Time-anchoring |
| Classification | Confidentiality (public / internal / confidential / restricted) |
| Retention label | Legal hold / 1yr / 3yr / 7yr / permanent |
| Status | Draft / under review / approved / executed / superseded |
| Counterparty | For contracts |
| Tags / topics | Cross-cut categorization |
| Related records | Parent / superseded-by / referenced-by |

## Pre-file validation

1. **Destination exists & accessible** — site, library, folder confirmed
2. **Filename complies with convention** — auto-rename if not
3. **Filename conflict resolution** — preview overwrite vs new-version vs rename
4. **Metadata fields valid** — schema-check required fields
5. **Permissions sensible** — confidential content not landing in public location
6. **Classification consistent with destination** — restricted document → restricted library
7. **PII / secrets scan** — coordinate with [[audit-pii]] for sensitive content
8. **Retention obligations** — long-term records into retention-managed locations
9. **Legal hold** — if relevant, ensure hold preserved
10. **Audit trail** — system logs the filing; ensure attribution is correct

## Workflow

1. **Auth + connection** — system token / OAuth valid
2. **Validate destination** — folder exists; permissions to write
3. **Name files** per convention; resolve conflicts (preview)
4. **Apply metadata** — required + optional fields
5. **Set permissions** if explicit; inherit if default
6. **Upload / move**
7. **Verify** — re-read filed location; confirm metadata persisted
8. **Link / cross-reference** — update related records (e.g. CRM record pointer; ticket attachment; index page)
9. **For versioned**:
   - Save new version
   - Preserve prior (per system version history)
   - Update "current version" pointer in metadata
10. **Output URLs + identifiers** for downstream skills (e.g. [[update-crm]] linking the filed doc to a record)

## Patterns by document type

### Contracts (executed)
- Location: Legal / Contracts / <Counterparty>
- Metadata: Counterparty, Effective date, Expiry, Auto-renew flag, Classification = Confidential
- Permissions: Legal, sponsor, finance; restricted broader
- Retention: 7 years post-expiry (typical)

### Meeting notes
- Location: <Function>/<Project> / Meeting Notes
- Metadata: Meeting date, attendees, project
- Permissions: project team
- Retention: 1–3 years (calibrate)

### Reports
- Location: <Function>/<Project> / Reports
- Metadata: Period, author, classification
- Permissions: as classification
- Retention: 3–7 years depending on type

### HR records
- Location: HR / <Employee> (with strict access controls)
- Metadata: Employee ID, doc type, effective date
- Permissions: HR + employee + manager (varies)
- Retention: per labor / privacy law (varies by jurisdiction)

### Financial documents
- Location: Finance / <Year> / <Type>
- Metadata: Period, type, vendor / customer
- Retention: 7 years (US tax); longer in some jurisdictions

### Engineering artifacts
- Location: Engineering / <Project> / Specs (or wiki)
- Metadata: Owner, status, version
- Retention: as long as system in use + retention period

## Output contract

```json
{
  "system": "sharepoint",
  "filed": [
    {
      "source": "/local/path/AcmeMSA_v3_executed.pdf",
      "destination": "https://yourorg.sharepoint.com/sites/Legal/Contracts/Acme/AcmeMSA_Executed_2026-05-22_v3.pdf",
      "metadata_applied": {
        "Counterparty": "Acme Corp",
        "DocType": "MSA",
        "EffectiveDate": "2026-05-22",
        "Classification": "Confidential",
        "Retention": "7yr_post_expiry",
        "Status": "Executed"
      },
      "permissions": {"readers": ["Legal", "Procurement", "VP Eng"], "editors": ["Legal"]},
      "version": 3
    }
  ],
  "cross_references": [
    {"system": "salesforce", "object": "Opportunity", "id": "0061000001XYZ", "field": "MSA_Document_Link", "value": "https://..."}
  ],
  "warnings": ["Existing draft v2 superseded; preserved in version history"]
}
```

## Edge cases & failure modes

- **Wrong destination folder** — common; verify by spot-checking 2 of bulk filings
- **Permission inheritance surprises** — folder permissions cascade; landing a confidential doc in an open folder leaks it
- **Filename collisions** — versioning vs overwrite vs rename — wrong choice can destroy prior versions
- **Metadata schema drift** — admins update taxonomy; refresh schema before bulk operations
- **Required fields missing** — system rejects without; surface and request
- **Tenant boundaries** — external-shared content sometimes routes through different sites
- **Legal hold preservation** — don't move / rename docs under hold
- **OneDrive vs SharePoint** — personal vs team libraries; choose appropriate
- **File size limits** — many systems cap; chunk or use alternative for very large
- **Concurrent edits / lock contention** — wait or coordinate
- **Long path issues** — Windows / SharePoint path length limits
- **Special characters in filenames** — strip or substitute (`<>:"/\|?*`)
- **PII / classification mismatch** — sensitive content in unsecured location is a finding
- **Records management overrides** — RM-managed libraries may enforce metadata + retention; respect
- **Cross-tenant transfer** — files moved across tenants may lose metadata; check
- **Sync / hybrid local-cloud confusion** — files appearing in two locations
- **Indexing delay** — search may not return newly filed doc immediately
- **Templated automation noise** — bulk-filed docs flood notification subscribers

## Disclaimers

- Records retention is legally significant; consult records management for retention policies
- Classification decisions drive access; misclassification creates exposure
- Audit logs record who filed what when; assume traceability

## Related skills

- [[extract-data]] — to derive metadata from document content
- [[audit-pii]] — to verify classification before filing
- [[audit-compliance]] — when filing is itself part of a control
- [[update-crm]] — to link filed document to CRM record
- [[create-ticket]] — to spawn a review task on the filed document
- [[post-update]] — to notify a channel that the document is now available
