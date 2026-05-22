---
name: procurement-spend-analysis
description: Categorize and analyze spend data — by category, vendor, business unit, geography, contract status — to identify consolidation opportunities, maverick spend, contract leakage, supplier concentration risk, and category strategy inputs. Use for annual spend cubes, savings opportunity identification, category strategy, and vendor consolidation initiatives.
---

# procurement-spend-analysis

Take raw spend data (AP, P-card, ERP extracts) and turn it into a categorized, structured spend cube with insights: spend by category and vendor, supplier concentration, maverick spend, contract coverage, and identified savings opportunities. Designed for procurement teams, CFO finance ops, and category management.

## When to use

Invoke this skill when:
- An annual spend analysis (spend cube) is being built
- Cost-savings program needs target identification
- Supplier consolidation initiative needs evidence base
- Maverick spend (off-contract) needs surfacing
- Tail-spend (long-tail small vendors) needs management strategy
- Category strategy needs spend baseline
- Compliance / risk review of supplier base

## Inputs

- **spend_data** (required): AP transactions, P-card transactions, expense report data — ideally including PO/non-PO flag, GL coding, BU, geography, vendor, payment amount, currency, invoice date
- **vendor_master** (optional): for clean vendor identity
- **contracts_register** (optional): for contract coverage analysis
- **category_taxonomy** (optional): UNSPSC, custom, or hybrid
- **time_window** (required): typically annual or rolling 12 months
- **currency** (optional): reporting currency for FX-normalized view
- **business_units** (optional): drill dimension
- **mode** (optional): `full_cube`, `savings_opportunities`, `maverick`, `concentration`, `tail_spend`, `category_deep_dive`, `compliance_risk`
- **output_format** (optional): `markdown` (default), `xlsx` (cube + pivots), `bi_dashboard`, `json`

## Standard outputs

1. **Total addressable spend** — gross spend in scope
2. **By category** — spend hierarchy (Level 1 → 2 → 3)
3. **By vendor** — top N + tail
4. **By business unit / geography**
5. **PO vs non-PO**
6. **Contract coverage** — % of spend with active contract
7. **Maverick spend** — off-contract spend within categories where a contract exists
8. **Concentration metrics** — Pareto curve; top 10% of vendors as % of spend; HHI
9. **Vendor count** — total + per category (proliferation signal)
10. **Year-over-year** (if prior period)
11. **Risk flags** — single-source dependencies; sanctioned / restricted vendors; cyber / data risk; financial distress signals
12. **Savings opportunities** — specific, sized

## Category taxonomy

Common L1 categories (UNSPSC-aligned, simplified):
- IT (hardware, software, cloud, services)
- Professional services (consulting, legal, audit, staff aug)
- Marketing & advertising
- Facilities (rent, utilities, maintenance, FF&E)
- Travel & expense
- HR (recruiting, benefits admin, learning)
- Logistics & shipping
- Office supplies & equipment
- Telecom
- Direct materials (industry-specific)
- Capex (equipment, construction)

Sub-levels go deeper (e.g. IT → Software → SaaS subscriptions → CRM platforms).

## Workflow

1. **Ingest & profile data** — see [[analyze-spreadsheet]] for profiling
2. **Clean vendor master**
   - Normalize vendor names (Acme Corp = Acme Corporation = ACME Inc. → "Acme Corp")
   - Reconcile DBAs and subsidiaries (parent rollup for concentration analysis)
   - Strip out non-vendor payments (intercompany, payroll, tax, employee reimbursement)
3. **Categorize spend** — vendor → category map
   - Use vendor master + GL account + invoice description
   - For ambiguous vendors, multi-category split possible
   - Cover ≥95% of spend confidently; tag remainder as "uncategorized" for review
4. **Apply hierarchy** — L1 / L2 / L3
5. **PO vs non-PO classification**
6. **Contract coverage**
   - Match vendor spend to contracts register
   - Identify spend under contract vs off-contract
   - Identify vendors with contracts but spend below minimums (under-utilization)
7. **Concentration analysis**
   - Pareto: top 5 / 10 / 20 / 100 vendors as % of spend
   - HHI per category (concentration)
   - Single-source flags (one vendor in a category)
8. **Maverick spend identification**
   - Categories where a preferred supplier exists but other vendors are paid
   - Maverick spend as % of category spend
9. **Tail spend**
   - Long-tail of small vendors (often >50% of vendors are <1% of spend)
   - Consolidation candidates
10. **Anomaly detection**
    - Vendors with growth >50% YoY
    - New large vendors (no prior activity)
    - Round-number invoices (potential split-purchase to avoid threshold)
    - Same-vendor multiple-account leakage
11. **Risk pass**
    - Sanctioned entities (cross-check with [[banking-kyc-check]] style sanctions lists)
    - Cyber risk (SaaS without security review)
    - Financial distress (chain to [[research-company]] for material vendors)
    - Geographic / geopolitical exposure
    - Modern Slavery Act / forced labor in supply chain
12. **Savings opportunities** — quantify:
    - Consolidation: vendor count reduction → volume leverage
    - Demand management: usage reduction
    - Price benchmarking: above-market spend
    - Contract renegotiation
    - Insourcing certain spend
    - SKU rationalization
13. **Output** — cube + insights + opportunities

## Output contract

```json
{
  "period": "FY2025 (CY 2025)",
  "currency": "USD",
  "total_spend_usd": 184320000,
  "by_category_l1": [
    {"category": "IT", "spend_usd": 38100000, "share_pct": 20.7, "vendor_count": 247, "po_pct": 0.84, "contract_coverage_pct": 0.71},
    {"category": "Professional Services", "spend_usd": 29400000, "share_pct": 16.0, "vendor_count": 312, "po_pct": 0.42, "contract_coverage_pct": 0.55}
  ],
  "top_vendors": [
    {"rank": 1, "vendor": "AWS", "category": "IT - Cloud", "spend_usd": 14200000, "share_of_total": 0.077, "yoy_change_pct": 0.18, "contract_status": "active"},
    {"rank": 2, "vendor": "Salesforce", "spend_usd": 8800000, "category": "IT - SaaS", "share_of_total": 0.048, "yoy_change_pct": 0.12, "contract_status": "active_renewing_2026q3"}
  ],
  "concentration": {
    "top10_share": 0.42,
    "top100_share": 0.78,
    "hhi_overall": 412,
    "single_source_categories": ["IT - Identity (1 vendor)", "Marketing - Programmatic (1 vendor)"]
  },
  "maverick_spend": {
    "total_usd": 4820000,
    "as_pct_of_addressable": 0.026,
    "top_categories": [
      {"category": "IT - SaaS", "maverick_usd": 1320000, "preferred_supplier": "Vendor X", "off_contract_vendors": ["Vendor A", "Vendor B"]}
    ]
  },
  "tail_spend": {
    "vendors_under_50k_each": 1842,
    "total_usd": 18200000,
    "share_of_total": 0.099,
    "consolidation_candidates": [
      {"category": "Office supplies", "tail_vendor_count": 124, "tail_spend_usd": 412000, "consolidation_potential_usd": 80000}
    ]
  },
  "risk_flags": [
    {"vendor": "Vendor Y", "category": "IT - Saas", "concern": "Vendor Y received material adverse press in Q1 2026 — financial stability uncertain", "spend_usd": 1240000, "mitigation": "Engage with Vendor relationship manager; identify alternative providers"}
  ],
  "savings_opportunities": [
    {
      "title": "Consolidate office-supplies tail",
      "category": "Office supplies",
      "current_state": "124 small vendors across 8 regions, $412K spend",
      "opportunity_size_usd": 80000,
      "approach": "Negotiate national agreement with top-2 incumbents",
      "effort": "Medium",
      "owner": "Indirect category manager"
    },
    {
      "title": "Renegotiate Salesforce renewal Q3 2026",
      "category": "IT - SaaS - CRM",
      "current_state": "$8.8M annual; ramp deal expired",
      "opportunity_size_usd": 1200000,
      "approach": "Benchmark + competitive RFP positioning + multi-year commit in exchange for discount",
      "effort": "High",
      "owner": "VP Procurement + CIO"
    }
  ],
  "yoy_observations": [
    "IT spend up 14% YoY driven by cloud growth (AWS +18%)",
    "Professional services up 22% YoY — investigate Big-4 consulting spend",
    "New vendor 'Vendor Z' jumped to $2.4M spend from $0 — confirm contract and category"
  ],
  "warnings": [
    "8% of spend (~$15M) uncategorized after first pass — recommend manual review of top uncategorized vendors",
    "Contract coverage analysis dependent on contracts-register completeness; flagged categories may have unrecorded contracts"
  ]
}
```

## Edge cases & failure modes

- **Vendor master messiness** — biggest analysis blocker; invest in normalization first
- **Multi-currency** — convert at period-average FX; preserve original
- **Intercompany / transfer pricing** — exclude from external spend
- **Capex vs opex** — categorize separately
- **Refunds / credits** — net out
- **Mid-year vendor name changes / acquisitions** — track parent rollup
- **Holding companies** — pay invoices to subsidiary, contract with parent
- **P-card category leakage** — often not GL-coded carefully; OCR / MCC enrichment helps
- **One-time large project spend** — distorts category baseline; surface separately
- **Pass-through spend** — e.g. consulting that flows to subcontractors; clarify methodology
- **Shadow IT** — software bought on personal cards / expense reports; surface
- **Geographic regulatory limits** (sanctioned countries) — flag
- **Sustainable / ESG considerations** — supplier ESG; modern slavery; carbon scoring
- **Stale contracts register** — auto-expired contracts in active list; reconcile
- **Reporting line confusion** (cost-center vs business-unit) — pick canonical
- **Anti-bribery red flags** — payments to politically exposed persons, government-linked entities, unusual jurisdictions
- **Privacy** — vendor data may include personal data (sole proprietors); apply privacy regime

## Disclaimers

- Spend analysis quality depends on data quality; clean before analyzing
- Categorization is heuristic; manual review of edge cases produces better category maps over time
- Savings opportunities are estimates; actual savings depend on execution
- Not procurement, financial, or legal advice; consult qualified specialists

## Related skills

- [[analyze-spreadsheet]] — for the underlying data analysis mechanics
- [[clean-data]] — for vendor master normalization
- [[extract-data]] — for invoice-level extraction if needed
- [[research-company]] — for material-vendor viability checks
- [[compare-vendors]] / [[compare-pricing]] — for consolidation candidate evaluation
- [[decide-vendor]] — for the formal selection process when consolidating
- [[write-memo]] — for the procurement savings memo to leadership
- [[write-presentation]] — for the category strategy deck
