---
name: banking_kyc_checker
description: KYC document verification — identity, address, ultimate beneficial owner, sanctions / PEP screening, source-of-funds plausibility, document authenticity signals. Use for onboarding individuals and entities, periodic refresh, enhanced due diligence (EDD), and remediation. Surfaces findings; does not adjudicate.
---

# banking-kyc-check

Structured Know Your Customer document review and risk assessment. Verifies identity / address / beneficial ownership, runs sanctions and PEP screening signals, checks for document authenticity red flags, and assesses source-of-funds plausibility. Produces a findings package for compliance / FCC officer adjudication. Not adjudication itself.

## When to use

Invoke this skill when:
- A new customer (individual or entity) is being onboarded and KYC artifacts need review
- A periodic refresh is due (typically 1 / 3 / 5 years depending on risk band)
- Enhanced due diligence (EDD) is triggered (high-risk geography, PEP, complex structure)
- A remediation cycle requires re-review of a portfolio
- A transaction monitoring alert needs context-gathering against KYC

## Inputs

- **subject** (required): individual or entity name + identifiers
- **subject_type** (required): natural person / sole proprietor / partnership / corporation / trust / nonprofit / fund
- **jurisdiction** (required): country of residence / incorporation + operating jurisdictions
- **documents** (required): submitted KYC docs (ID, proof of address, incorporation, UBO declaration, source-of-funds)
- **risk_band** (optional): customer risk tier driving review intensity
- **purpose_of_account** (optional): stated purpose + expected activity profile
- **sanctions_lists** (required for screening): OFAC SDN, EU consolidated, UN, UK HMT, others as applicable
- **pep_database** (required for screening)
- **adverse_media** (optional)
- **mode** (optional): `cdd` (standard), `edd` (enhanced), `refresh`, `remediation`
- **output_format** (optional): `markdown` (default), `findings_package`, `json`

## Extraction & verification targets

### Identity (natural person)
- Full legal name (per official document)
- Date of birth
- Nationality
- Government-issued ID number + type
- ID expiry
- Document authenticity signals (machine-readable zone consistency, security features visible in image, optical / hologram cues for high-res scans)
- Selfie / liveness match (if biometric in scope)
- Aliases / former names

### Address verification
- Current residential / business address
- Proof of address recent (typically ≤3 months for utility / bank statement)
- Document type acceptable (utility / bank statement / lease / gov correspondence)
- Address matches across documents
- Address country consistency with claimed residence

### Entity verification
- Legal name + registered name
- Registration number + jurisdiction
- Date of incorporation
- Registered address
- Operating address (if different)
- Business activity / industry code
- Directors / officers
- Authorized signatories
- Articles / certificate of incorporation
- Good standing certificate (if material)

### Beneficial ownership
- All UBOs ≥ ownership threshold (25% in most jurisdictions; lower in some / for high risk)
- Ownership chain (for layered structures)
- For each UBO: full identity per natural-person checklist above
- Control persons (governance, voting, by-other-means)
- Politically Exposed Person (PEP) status per UBO

### Sanctions / PEP / adverse media screening
- Name match (with fuzzy matching + transliteration handling)
- Date-of-birth corroboration where available
- Address corroboration
- Match status: confirmed / false positive / unresolved
- For confirmed matches: jurisdiction of listing + program

### Source of funds (SOF) / source of wealth (SOW)
- Stated source (employment / business / investment / inheritance / sale)
- Plausibility against profile (e.g. salary range vs claimed wealth)
- Documentation supporting (pay stubs / tax returns / sale agreement / inheritance docs)
- Red flags (rapid wealth accumulation without trail; cash-heavy)

### Expected activity profile
- Initial deposit
- Expected transaction volumes / frequency / counterparties
- Geographies of activity
- Used by transaction monitoring as baseline

### Document authenticity red flags
- Inconsistent fonts / alignment
- Photocopy of a photocopy quality
- MRZ inconsistencies on IDs
- Date inconsistencies (issue after expiry shown)
- Edge artifacts suggesting tampering
- Image metadata mismatches (when available)

## Risk factors (drives EDD)

| Factor | Risk signal |
|---|---|
| Geography | FATF high-risk / blacklisted; high-risk per institution policy |
| Industry | Cash-intensive, crypto, MSB, gambling, adult, weapons, art |
| Customer type | PEP, complex trust, shell-like structures, NGOs with cross-border |
| Product | Private banking, correspondent banking, trade finance, crypto |
| Channel | Non-face-to-face, agents, intermediaries |
| Activity | Unusual size / frequency / pattern for profile |

## Workflow

1. **Confirm jurisdictional framework** — local AML/CFT law, FATF guidance, institution policy
2. **Document intake & integrity** — files received, legible, not tampered (run authenticity checks)
3. **Identity verification**
   - Cross-check fields across documents
   - Validate ID format / checksums (e.g. NIN / Aadhaar / SSN structure where applicable)
   - Liveness / biometric if in scope
4. **Address verification** — recency, type, matches
5. **Entity verification (if applicable)** — registry lookup, articles, directors
6. **UBO drill-down** — chase ownership chain to natural persons ≥ threshold; verify each
7. **Sanctions screening** — across required lists; surface matches
8. **PEP screening** — domestic + foreign PEPs + family / close associates
9. **Adverse media** — material negative news; weight by severity and recency
10. **Source of funds plausibility** — corroborate; flag anomalies
11. **Compose risk picture** — combine signals into risk band
12. **EDD triggers** — if high risk, list additional steps (interview, additional docs, senior management approval)
13. **Findings package**
    - Identity verification status
    - Address verification status
    - Sanctions / PEP / adverse media hits
    - UBO map
    - SOF status
    - Open items
    - Recommended risk band
    - Recommended next action (approve / EDD / decline / hold for officer review)

## Output contract

```json
{
  "subject": {"type": "entity", "name": "Acme Holdings Pte Ltd", "jurisdiction": "Singapore"},
  "mode": "edd",
  "identity_verification": {
    "documents_reviewed": ["Certificate of Incorporation 2019", "ACRA bizfile 2026-04", "Directors list 2026-04"],
    "status": "verified",
    "issues": []
  },
  "address_verification": {"status": "verified", "evidence": "ACRA bizfile + recent utility for operating premises"},
  "ubos": [
    {
      "name": "Tan Wei Ming",
      "ownership_pct": 60,
      "control_via": "direct",
      "identity_verified": true,
      "is_pep": "no",
      "sanctions_hit": "none",
      "adverse_media_hit": "none"
    },
    {
      "name": "Capital Partners LP",
      "ownership_pct": 40,
      "control_via": "ownership_chain",
      "drill_down_required": true,
      "drilldown_status": "natural-person UBO Kim Hyun-jung identified at 28% effective ownership"
    }
  ],
  "sanctions_screening": {
    "lists_screened": ["OFAC SDN", "EU consolidated", "UN", "UK HMT", "MAS-Singapore"],
    "hits": [],
    "false_positives_resolved": 2
  },
  "pep_screening": {"hits": [], "associations_checked": ["family", "close_associates"]},
  "adverse_media": {"material_hits": [], "monitored_topics": ["fraud", "sanctions", "regulatory action"]},
  "source_of_funds": {
    "stated": "Operating revenue from logistics business + capital from Capital Partners LP",
    "documents_reviewed": ["Audited financials 2024", "LP subscription agreement"],
    "plausibility": "consistent with profile",
    "red_flags": []
  },
  "expected_activity": {
    "initial_deposit_usd": 250000,
    "monthly_volume_usd": 1500000,
    "counterparty_geographies": ["SG", "MY", "ID", "VN"]
  },
  "risk_assessment": {
    "band": "Medium",
    "rationale": "Layered structure with offshore LP requires periodic refresh; otherwise standard logistics profile",
    "edd_outcome": "approve_with_periodic_review"
  },
  "recommended_action": "Approve onboarding with annual refresh; transaction monitoring profile per stated activity",
  "open_items": [],
  "disclaimers": ["This is documentation review, not a regulatory adjudication. Officer / committee review required for material decisions."]
}
```

## Edge cases & failure modes

- **High-risk jurisdiction** — FATF blacklist or grey list; EDD mandatory
- **Shell-company indicators** — registered agent address, recently incorporated, no operating history; surface
- **Complex structures** (multi-layer offshore, foundations, trusts) — drill carefully; sometimes UBO unreachable
- **PEP family / associates** — domestic PEP family often misses screening; explicit check
- **Document forgery sophistication** — high-quality forgeries; flag suspicious, don't accuse; refer to specialist team
- **Sanctioned jurisdiction** — refuse onboarding; report internally per program
- **Crypto / digital-asset clients** — additional EDD (wallet provenance, exchange counterparty risk)
- **Charities / NGOs with cross-border** — specific guidance; not necessarily high risk but specific checks
- **MSB / payment service customers** — risk inheritance from their customer base
- **Politically charged jurisdictions** — political-economy considerations alongside formal sanctions
- **PHI / sensitive personal info** — KYC contains PII (often special category); handle per local law
- **Refresh cycles** — risk-band drives frequency; missing a refresh is a compliance finding
- **Adverse media false positives** — common names → many irrelevant hits; require corroboration
- **Sanctions update lag** — list updates can be daily; ensure freshness
- **Lookback** — for remediation, prior periods reviewed against current list state
- **Right to be forgotten conflicts** — GDPR vs AML record retention (AML usually wins)

## Disclaimers

- This is documentation review and risk assessment support; not a regulatory adjudication
- Officer / committee review and final approval mandatory for onboarding decisions
- AML / CFT requirements vary by jurisdiction; verify against current local law
- PEP / sanctions data is point-in-time; refresh
- Not legal advice; consult qualified counsel for ambiguous cases

## Related skills

- [[read-pdf]] / [[read-image]] — to ingest KYC documents
- [[extract-data]] — to extract structured KYC fields
- [[audit-pii]] — for PII handling
- [[research-person]] / [[research-company]] — to enrich screening with public information
- [[analyze-policy]] — for jurisdictional framework alignment
- [[write-memo]] — for EDD case file
