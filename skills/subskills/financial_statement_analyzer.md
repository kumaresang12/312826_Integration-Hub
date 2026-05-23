---
name: financial_statement_analyzer
description: Parse financial statements (income statement, balance sheet, cash flow), compute standard ratios and metrics, detect anomalies, and produce a financial health summary. Use when the user supplies 10-K/10-Q/annual reports, management accounts, board packs, or raw GL exports. Not investment advice.
---

# analyze-financials

Read financial statements and produce structured metrics, trends, ratios, and flags. Designed for management review, due diligence, FP&A, and board prep. Not investment advice.

## When to use

Invoke this skill when:
- The user provides financial statements: 10-K, 10-Q, annual report, audited financials, management accounts, board pack, P&L/BS/CF exports, trial balance
- The user asks to "review the financials", "compute ratios", "compare years", "spot anomalies", "build a quality-of-earnings view", or "summarize for the board"
- Due diligence, lender review, M&A target screening, or investor analysis

Always pair output with a disclaimer that this is not investment or accounting advice.

## Inputs

- **statements** (required): PDF/Excel/CSV; route through [[read-pdf]] / [[read-xlsx]] first
- **periods** (optional): years/quarters to compare (default = all available)
- **company_type** (optional): `public`, `private`, `nonprofit`, `government`
- **industry** (optional): drives benchmark ratios (SaaS, manufacturing, retail, banking, etc.)
- **standard** (optional): `gaap`, `ifrs`, `local` — affects line-item naming and classification
- **currency** (optional): reporting currency
- **mode** (optional): `summary` (default), `ratios`, `trend`, `quality_of_earnings`, `cash_flow`, `working_capital`, `full`
- **output_format** (optional): `markdown` (default), `json`, `xlsx`

## Extraction targets

### Income statement
- Revenue (by segment if available), recognition policy
- COGS, gross profit, gross margin
- Operating expenses: S&M, R&D, G&A
- Operating income (EBIT), operating margin
- Other income/expense, interest, taxes
- Net income, EPS (basic & diluted)
- Non-GAAP measures (EBITDA, adjusted EBITDA) — with reconciliation
- One-time items / restructuring / impairment

### Balance sheet
- Current assets: cash, AR, inventory, prepaid, other current
- Non-current assets: PP&E, intangibles, goodwill, deferred tax, other LT
- Current liabilities: AP, accrued, deferred revenue, ST debt, current portion of LT debt
- Non-current liabilities: LT debt, deferred tax, pension, other LT
- Equity: common stock, APIC, retained earnings, AOCI, treasury, non-controlling

### Cash flow statement
- CFO: net income + non-cash + working capital changes
- CFI: capex, acquisitions, divestitures, investments
- CFF: debt issuance/repayment, equity issuance/buyback, dividends
- FX impact; ending cash
- Free cash flow = CFO − capex

### Notes / disclosures
- Revenue recognition policy
- Segment reporting
- Customer concentration
- Stock-based compensation
- Debt schedule (maturities, covenants, rates)
- Lease commitments
- Contingencies / litigation
- Going concern language
- Auditor opinion (clean / qualified / adverse / disclaimer)
- Subsequent events
- Related-party transactions

## Standard ratios & metrics

### Profitability
- Gross margin = Gross profit / Revenue
- Operating margin = EBIT / Revenue
- Net margin = NI / Revenue
- EBITDA margin
- Return on Assets (ROA) = NI / avg total assets
- Return on Equity (ROE) = NI / avg equity
- Return on Invested Capital (ROIC) = NOPAT / invested capital

### Liquidity
- Current ratio = current assets / current liabilities
- Quick ratio = (current assets − inventory) / current liabilities
- Cash ratio = cash / current liabilities
- Working capital = current assets − current liabilities

### Leverage / solvency
- Debt / Equity
- Debt / EBITDA
- Net Debt = total debt − cash
- Interest coverage = EBIT / interest expense
- Fixed charge coverage

### Efficiency
- DSO = (AR / Revenue) × 365
- DPO = (AP / COGS) × 365
- DIO = (Inventory / COGS) × 365
- Cash conversion cycle = DSO + DIO − DPO
- Asset turnover = Revenue / avg total assets

### Growth
- YoY revenue growth, CAGR over N years
- Rule of 40 (SaaS): growth % + FCF margin %
- Same-store / organic growth (if disclosed)

### SaaS-specific (when applicable)
- ARR, NRR/GRR, ACV/ARPA
- CAC, CAC payback, LTV/CAC
- Magic number
- Burn multiple = net burn / net new ARR

### Banking-specific (when applicable)
- Net interest margin, efficiency ratio, NPL ratio, Tier 1 capital, LCR

### Cash flow quality
- CFO / Net Income (>1 is healthy; persistently <1 = red flag)
- FCF / Net Income
- Capex / Depreciation (sustained <1 = under-investment; >>1 = growth investment)

## Workflow

1. **Ingest cleanly**
   - Route PDF through [[read-pdf]] mode=`tables`; route Excel through [[read-xlsx]] mode=`both` (values + formulas)
   - Identify periods, currency, and units (millions/thousands — easy to miss)
   - Confirm whether figures are audited, reviewed, or management-prepared

2. **Reconstruct statements**
   - Build three normalized tables: IS, BS, CF, with one column per period
   - Map every line to a standard chart of accounts (GAAP/IFRS)
   - Preserve original labels alongside normalized ones

3. **Sanity checks (critical)**
   - BS balances: Assets = Liabilities + Equity in every period
   - Equity roll-forward: prior equity + NI − dividends + issuance − buybacks − OCI = ending equity
   - CFO reconciles to NI via the indirect method
   - Cash on BS matches ending cash on CFS
   - Revenue ties to segment breakdowns
   - Subtotals add up (footing & cross-footing)
   - Flag any discrepancy explicitly — do NOT silently adjust

4. **Compute ratios**
   - For each ratio, compute across all periods
   - Use period-average for BS items in ratios that mix IS and BS (ROA, ROE, asset turnover)
   - Flag where data is missing — show what you have, not a fabricated value

5. **Trend analysis**
   - YoY and QoQ deltas in % and absolute
   - Inflection points (sign changes in margins, growth deceleration)
   - Multi-period trajectory (improving / stable / deteriorating)

6. **Benchmark (when industry provided)**
   - Compare key ratios to industry medians (note source and vintage of benchmark)
   - Surface where company is materially above/below

7. **Anomaly & red-flag detection**
   - Revenue growth ↑ but AR growth ↑ faster → channel stuffing or collections issue
   - Inventory ↑ faster than COGS → demand softening / obsolescence risk
   - Goodwill = large % of assets → impairment risk
   - CFO < NI persistently → earnings quality concern
   - Capex ↓ for multiple periods → potential under-investment
   - Customer concentration > 10% from one customer → revenue risk
   - One-time gains masking weak operating performance
   - Frequent restatements
   - Change in accounting policy or auditor
   - Going concern language in notes
   - Off-balance-sheet items (operating leases pre-ASC842, JVs, VIEs)
   - Cookie-jar reserves (large accruals reversed in subsequent periods)
   - Negative working capital trend in non-subscription business
   - Cash ↓ but debt unchanged → operational burn
   - Material related-party transactions

8. **Quality of earnings (mode=`quality_of_earnings`)**
   - Strip out one-time, non-recurring items
   - Normalize comp (run-rate vs. period)
   - Identify deferred revenue dynamics (in subscription, deferred rev change is a leading indicator)
   - Separate organic from inorganic growth (acquired revenue)
   - Adjusted EBITDA bridge to GAAP

9. **Working-capital deep dive (mode=`working_capital`)**
   - Track DSO/DPO/DIO trends
   - Cash conversion cycle
   - Seasonal patterns
   - WC as % of revenue (should be stable in steady-state)

10. **Summary writing**
    - Headline financial health rating (with rationale, not a single number)
    - Top 3–5 positives + top 3–5 concerns
    - Specific questions for management
    - Recommended deep-dives

## Output contract

```json
{
  "company": {"name": "...", "ticker": "...", "fiscal_year_end": "..."},
  "currency": "USD",
  "units": "millions",
  "periods": ["FY2023", "FY2024", "FY2025"],
  "statements": {
    "income_statement": [{"line": "Revenue", "values": [100, 120, 145]}],
    "balance_sheet": [{"line": "Cash", "values": [20, 18, 25]}],
    "cash_flow": [{"line": "CFO", "values": [15, 10, 20]}]
  },
  "ratios": {
    "gross_margin": [0.62, 0.61, 0.59],
    "current_ratio": [1.8, 1.7, 1.9],
    "debt_to_ebitda": [2.1, 2.5, 2.3]
  },
  "trend": {"revenue_cagr_3y": 0.205, "operating_margin_trend": "declining"},
  "anomalies": [
    {"severity": "High", "issue": "DSO increased from 42 to 67 days", "implication": "Possible collections issue or channel stuffing", "follow_up": "Review AR aging"}
  ],
  "quality_of_earnings": {
    "adjusted_ebitda": [25, 28, 30],
    "one_time_items": [{"period": "FY2024", "amount": 5, "description": "Restructuring"}]
  },
  "benchmarks": [
    {"metric": "gross_margin", "company": 0.59, "industry_median": 0.65, "delta": -0.06}
  ],
  "management_questions": ["Why did DSO increase?", "Source of FY24 restructuring charge?"],
  "headline": "Revenue growth strong but margin compression and working-capital deterioration warrant scrutiny",
  "disclaimer": "Not investment or accounting advice."
}
```

## Edge cases & failure modes

- **OCR'd financials** — numbers are easy to mis-OCR; spot-check footings; flag low-confidence rows
- **Different fiscal year-ends** — annualize before comparing periods
- **Currency / FX** — convert at appropriate rate; flag FX-driven changes separately from operational
- **Restated periods** — use restated figures; note any prior period adjustments
- **Acquisition / divestiture** — strip inorganic when computing growth; pro-forma where possible
- **Stub periods** — short fiscal years from cutoff change; annualize cautiously
- **Different standards across periods** (e.g. ASC 606 transition) — note transition impact
- **Off-balance-sheet items** — operating leases pre-2019, JVs, VIEs — surface explicitly
- **Aggressive non-GAAP** — compare adjusted vs. GAAP carefully; "adjusted EBITDA" definitions vary
- **Insufficient data** — request the missing statements; don't infer ratios from partial data
- **Forecasts vs actuals** — never mix; clearly label projections
- **Industry-specific charts of accounts** — banking, insurance, real estate have unique line items

## Disclaimers (always include)

- Generated analysis; may contain errors
- Not investment, accounting, or tax advice
- Validate every material number against the source before relying
- Industry benchmarks are point-in-time and may not reflect current conditions

## Related skills

- [[read-pdf]] / [[read-xlsx]] — to ingest statements
- [[analyze-spreadsheet]] — for raw GL or transaction-level analysis
- [[write-memo]] — to communicate findings to a decision-maker
- [[write-report]] — for full due-diligence write-up
- [[write-presentation]] — for board-pack version
