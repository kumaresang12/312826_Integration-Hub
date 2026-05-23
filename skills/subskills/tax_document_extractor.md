---
name: tax_document_extractor
description: Pull tax-relevant data from source documents — W-2, 1099 family, K-1, foreign tax statements, receipts, invoices, depreciation schedules, payroll registers, bank/brokerage statements. Use to populate tax return preparation, audit support, and tax-provision computations. Outputs structured records with provenance. Not tax advice.
---

# tax-document-extract

Extract tax-relevant fields from source documents into structured records for downstream tax preparation, provision calc, or audit. Designed for tax-prep staff, in-house tax teams, and audit defense. Handles US federal/state plus common international forms; the framework adapts.

## When to use

Invoke this skill when:
- Tax-prep ingestion of a client / employer's documents needs structuring
- Year-end provision calc needs source-document evidence
- Tax-audit defense requires document inventory + amounts
- Specific deductions need substantiation (donations, expenses, home office, mileage)
- Cross-border / foreign-tax docs need translation + extraction
- Estimated quarterly tax inputs need compiling

## Inputs

- **documents** (required): scans / PDFs / images / digital forms
- **jurisdiction** (required): US federal + state(s); other countries if applicable
- **tax_year** (required)
- **taxpayer_type** (required): individual / sole prop / partnership / S-corp / C-corp / trust / nonprofit
- **purpose** (optional): `prep` (return preparation), `provision`, `audit_defense`, `estimated_taxes`, `record_keeping`
- **already_extracted** (optional): prior years' data for consistency check
- **output_format** (optional): `markdown` (default), `xlsx` (tax-prep import format), `json`, software-specific exports (Lacerte, ProSeries, Drake, CCH, Thomson)

## Document types & key fields

### Wages
- **W-2 (US)**: employer, EIN, employee SSN, wages (Box 1), federal withholding (Box 2), Social Security wages (Box 3), Medicare (Box 5/6), state wages, state withholding, retirement contributions (Box 12 codes), HSA, dependent care
- **1042-S**: nonresident wages / fellowships; treaty articles
- **International equivalents**: P60 (UK), T4 (CA), Form 16 (IN), Lohnsteuerbescheinigung (DE)

### Investment / interest / dividends
- **1099-INT**: interest income, early withdrawal penalty, US Treasury interest, federal withholding
- **1099-DIV**: ordinary + qualified dividends, capital gains distributions, foreign tax paid
- **1099-B**: proceeds, basis, gain/loss, holding period — short vs long term
- **1099-MISC / 1099-NEC**: non-employee compensation, rents, royalties
- **1099-R**: distributions from retirement (taxable amount, gross, withholding, distribution code)
- **1099-S / 1099-SA / 1099-G / 1099-K**: real estate sales / HSA / state refunds / payment-card and third-party network

### Partnership / S-corp / trust
- **K-1 (1065 / 1120-S / 1041)**: each box has specific tax meaning; type of income/loss; passive vs nonpassive; AT-risk; basis
- Foreign equivalents

### Foreign
- **1099-OID**, FBAR (FinCEN 114) accounts, FATCA-related, foreign tax statements
- Foreign tax paid for FTC (foreign tax credit)

### Real estate / mortgage
- **1098**: mortgage interest, points, property taxes
- **1098-T**: tuition
- **1098-E**: student loan interest

### Deduction support
- Charitable contribution receipts (with required statements for ≥$250 and noncash valuations)
- Medical expense receipts + insurance reimbursements
- State / local income / property tax payments
- Business expenses (with mileage logs, home office calc, meals at right %)

### Business / self-employment
- Income (1099-NEC + invoices + cash income tracking)
- Expense detail by category (Schedule C lines)
- Depreciation schedules (Section 179, bonus, MACRS)
- Vehicle expense (mileage vs actual)
- Home office (square footage, exclusive use)
- Health insurance for self-employed

### Capital transactions
- Asset sales (cost basis, sale price, holding period, depreciation recapture)
- Like-kind exchanges (real property only post-TCJA)
- Wash sales

### Withholding & estimated payments
- W-2 withholding (federal + state + local)
- 1099 withholding
- Form 1040-ES quarterly estimated payments

### State-specific
- State wage / withholding boxes on W-2
- State conformity differences (NOL, Section 179, depreciation)
- Multistate apportionment

## Workflow

1. **Inventory documents** — list everything received; flag missing standard items per taxpayer profile
2. **Ingest** — route via [[read-pdf]] / [[read-image]] (OCR for scanned)
3. **Classify each document** by form type
4. **Extract fields** per form type (table above)
5. **Validate**:
   - SSN / EIN format
   - Numerical reconciliation (W-2 boxes; 1099-DIV totals)
   - Year correctness (FY2025 documents for FY2025 return)
   - Issuer info legible
6. **Cross-check across documents**:
   - All W-2s + 1099s account for stated total income
   - 1099-B totals match brokerage year-end statement
   - State wages aggregate matches federal where expected
7. **Year-over-year consistency** (if prior data provided)
   - New issuers / closed accounts
   - Material amount changes
   - Missing documents that appeared last year
8. **Flag items needing taxpayer input**:
   - Charitable noncash items requiring fair-value statements
   - Business expense categorizations
   - Home office facts
   - Cost basis on inherited / gifted assets
9. **Compute derived fields** where possible:
   - Total wages
   - Total interest
   - Total dividends (ord vs qual)
   - Cap gains short vs long
   - Total federal / state withholding
10. **Output to prep system format** — software-specific structured import

## Output contract

```json
{
  "taxpayer": {"name": "[name]", "ssn_last4": "1234", "filing_status": "MFJ", "tax_year": 2025},
  "jurisdiction": {"federal": true, "states": ["CA"]},
  "documents_received": [
    {"type": "W-2", "issuer": "Acme Corp", "ein": "12-3456789"},
    {"type": "1099-DIV", "issuer": "Vanguard"},
    {"type": "1099-B", "issuer": "Schwab"}
  ],
  "missing_expected": ["1098 (had mortgage interest 2024 — no 1098 received yet for 2025)"],
  "extractions": {
    "wages": [
      {"source": "W-2 Acme Corp", "box1": 142000, "box2_fed_withholding": 32100, "box3_ss_wages": 142000, "box5_medicare_wages": 142000, "state_wages_ca": 142000, "state_withholding_ca": 9800, "retirement_box12": [{"code": "DD", "amount": 14800}]}
    ],
    "interest": [
      {"source": "1099-INT Bank XYZ", "box1_interest": 1284, "box4_fed_withholding": 0}
    ],
    "dividends": [
      {"source": "1099-DIV Vanguard", "box1a_ordinary": 4820, "box1b_qualified": 4520, "box2a_total_capgains": 612, "box7_foreign_tax": 84}
    ],
    "capital_transactions": [
      {"source": "1099-B Schwab", "short_term_proceeds": 0, "short_term_basis": 0, "long_term_proceeds": 18420, "long_term_basis": 14820, "long_term_gain": 3600, "covered": true}
    ]
  },
  "computed_totals": {
    "total_wages": 142000,
    "total_interest": 1284,
    "total_dividends_ordinary": 4820,
    "total_dividends_qualified": 4520,
    "total_lt_cap_gains": 3600,
    "federal_withholding": 32100,
    "state_withholding_ca": 9800
  },
  "items_needing_taxpayer_input": [
    "Charitable donations — receipts for ≥$250 contributions to verify substantiation",
    "Did you make any quarterly estimated payments? (no 1040-ES detected)",
    "Home office: confirm square footage and exclusive use status",
    "1098 mortgage statement: confirm received or request from lender"
  ],
  "yoy_observations": [
    "New 1099-DIV from Vanguard (no equivalent in 2024) — confirm account opened",
    "Wages up 8% YoY consistent with stated raise"
  ],
  "warnings": [],
  "disclaimers": [
    "Extraction support only; not tax advice. Final preparation requires qualified preparer review.",
    "Cross-check extracted values against original documents before filing.",
    "Tax law and form structures change annually; verify against current year."
  ]
}
```

## Edge cases & failure modes

- **Scanned / photographed forms** — OCR errors on critical numbers; spot-check totals; flag low confidence
- **Multiple W-2s for same taxpayer** — common with job changes; aggregate
- **Corrected forms (W-2c, 1099-CORR)** — supersede originals; use most recent
- **Mid-year address / state changes** — apportion withholding
- **Foreign source income** — treaty positions; foreign tax credit eligibility; FBAR / FATCA triggers
- **K-1 timing** — issued late; expect amendments
- **Crypto** — proceeds + basis reporting incomplete on many platforms; gather supplemental
- **Cost basis on inherited / gifted assets** — stepped up / carried over; needs taxpayer input
- **Like-kind exchange (1031)** — real property only; complex computations
- **Wash sales** — broker reports per-account; can miss cross-account; spot-check
- **State conformity** — some states decouple from federal (e.g. NOL, bonus depreciation, Sec 179)
- **Estimated tax safe harbors** — 110% prior year for high earners; track
- **Health insurance reconciliation** — 1095-A (marketplace) requires reconciliation; 1095-B/C informational
- **Dependent verification** — multiple-support agreements; head-of-household qualification
- **Identity protection PIN** — IRS IP PIN if issued
- **PHI / financial PII** — encrypt at rest and in transit; minimum necessary; secure transmission
- **Tax year confusion** (FY ≠ CY for some entities) — use entity's fiscal year
- **Statute of limitations** — typical 3 years; 6 years for substantial understatement; indefinite for fraud
- **AI-generated forms (fake documents)** — increasingly an issue; verify issuer

## Disclaimers

- This is extraction support, not tax preparation or tax advice
- Final return preparation requires qualified preparer (CPA, EA, attorney, or otherwise qualified)
- Tax law changes annually; this skill's defaults need annual recalibration
- Errors in extraction can compound through return; verification before filing is mandatory
- For audit defense, original documents and contemporaneous records are required

## Related skills

- [[read-pdf]] / [[read-image]] — to ingest forms
- [[extract-data]] — for schema-driven extraction
- [[clean-data]] — to normalize across sources
- [[audit-pii]] — for handling sensitive tax data
- [[analyze-spreadsheet]] — for ledger / register analysis
- [[write-memo]] — for tax-position memos
