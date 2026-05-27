---
name: spreadsheet_analyzer
description: Find patterns, anomalies, and insights in tabular data — from .xlsx/.csv exports, GL dumps, sales data, ops logs, time series, A/B tests. Profiles structure, validates data quality, detects outliers, finds correlations, segments populations, and explains the most important changes. Different from [[read-xlsx]] (which just parses) — this skill interprets.
---

# analyze-spreadsheet

Take tabular data and turn it into a structured analytical readout: data quality assessment, distribution profile, trend and segmentation analysis, anomaly detection, and the 3–5 insights a decision-maker actually cares about. Works on raw exports from any system — CRM, billing, ops, HR, marketing, finance.

## When to use

Invoke this skill when:
- The user provides a CSV / Excel file and asks "what's going on", "find anomalies", "what changed", "summarize trends", "spot outliers", "find patterns"
- A weekly business review needs a "what's interesting in the data" pass
- An ops team needs anomaly detection across a metric or log
- Finance needs a quality-of-data check before reporting
- Pricing / packaging / cohort analyses need to be run

For pure parsing / format conversion use [[read-xlsx]]; for financial-statement-specific analysis use [[analyze-financials]].

## Inputs

- **data** (required): `.csv`, `.tsv`, `.xlsx`, or a DataFrame-like input; route binary through [[read-xlsx]]
- **question** (optional but recommended): the specific question to answer (drives focus)
- **mode** (optional): `profile` (default — full overview), `anomalies`, `trends`, `segmentation`, `compare_periods`, `cohort`, `ab_test`, `correlations`, `full`
- **dimensions / metrics hints** (optional): user can flag which columns are dimensions (categorical) vs metrics (numeric)
- **time_column** (optional): for temporal analysis
- **group_by** (optional): segmentation column(s)
- **prior_period_or_baseline** (optional): for change analysis
- **expected_schema** (optional): for data-quality checks (vs known schema)
- **output_format** (optional): `markdown` (default), `json`, `xlsx` (with charts), `notebook`

## Extraction targets

1. **Schema profile** — column names, types, % nulls, % unique
2. **Distribution profile** per numeric column — min, max, mean, median, std, p5, p25, p75, p95, p99
3. **Distribution profile** per categorical column — cardinality, top N values + counts, long-tail size
4. **Data quality** — duplicates, missing values, type mismatches, outliers, encoding issues
5. **Trends** — over time, per dimension
6. **Anomalies** — outliers in metrics, breaks in trends, sudden distribution shifts
7. **Correlations** — between numeric columns; between categories and outcomes
8. **Segmentation** — natural clusters or specified groupings
9. **Cohort behavior** — when time + entity columns present
10. **A/B comparisons** — treatment vs control, statistical significance
11. **Composition / driver analysis** — what's driving an aggregate change
12. **Headline insights** — the 3–5 things worth telling someone about

## Workflow

1. **Load and profile**
   - Read via pandas / Polars / DuckDB depending on size
   - For >1M rows, use DuckDB or chunked processing
   - Always preserve original column names; provide normalized snake_case aliases
   - Detect encoding, delimiter, header row

2. **Infer schema**
   - Per column: dtype (int / float / string / datetime / boolean / categorical)
   - Be generous with date parsing but flag ambiguity (DD/MM vs MM/DD); ask the user when ambiguous
   - Detect IDs vs metrics (IDs that look numeric but shouldn't be summed)
   - Detect ratios / percentages stored as numbers
   - Flag columns that look like a mix of types (often a quality issue)

3. **Data quality report**
   - % nulls per column; surface columns with >5% null
   - Duplicate row check (full duplicates) and primary-key check if a candidate key exists
   - Outlier check per numeric column (IQR rule + Z-score; flag both)
   - Constant columns (only one value) — usually drop or flag
   - High-cardinality categoricals (often free-text leakage)
   - Negative values where they shouldn't appear
   - Future dates where they shouldn't appear
   - String columns with leading/trailing whitespace, mixed case where it implies the same value
   - Encoding artifacts (mojibake, smart quotes)

4. **Distribution profile**
   - Numeric: 5-number summary + mean + std + skew + kurtosis
   - Categorical: top 10 values + frequency + entropy
   - Datetime: min, max, range, density (gaps, weekends, off-hours patterns)
   - Histograms / spark-lines for the user-facing output

5. **Time series analysis (when `time_column` provided)**
   - Aggregate by day/week/month/quarter (auto-select based on range)
   - Trend: rolling mean, year-over-year, period-over-period
   - Seasonality detection (weekly / monthly / quarterly patterns)
   - Change-point detection (where the level or slope changed)
   - Anomaly detection (residuals from trend + seasonality)

6. **Segmentation (when `group_by` provided)**
   - Per-segment summary: count, key metrics, share of total
   - Segments with the biggest metric, biggest delta vs total
   - Segments with the biggest growth / decline
   - Suppress small-N segments (default <30 or <1% of population, configurable)

7. **Anomaly detection (mode=`anomalies`)**
   - Statistical outliers (modified Z, IQR)
   - Contextual outliers (within-segment outliers)
   - Collective outliers (small clusters of outliers that suggest a pattern)
   - Time-series anomalies (point, level shift, trend break)
   - Distinguish data-quality anomalies from real-world events
   - Each anomaly: what + when + how unusual + plausible explanations

8. **Composition / driver analysis (mode=`compare_periods`)**
   - When a top-line metric changed, decompose by dimensions to find drivers
   - Mix shift vs rate shift vs volume shift
   - Identify single segments responsible for an outsized share of the change

9. **Correlations (mode=`correlations`)**
   - Pearson for linear, Spearman for monotonic
   - Mutual information for non-linear / mixed-type
   - Surface only correlations that are both statistically and practically meaningful
   - Watch for spurious correlations (small N, multiple-comparison issues)

10. **A/B test analysis (mode=`ab_test`)**
    - Required: assignment column, outcome column, optional pre-period covariates
    - Compute: per-arm means, lift, confidence interval, p-value
    - Sample ratio mismatch check (assignment imbalance)
    - Sanity checks: outcome variance, novelty effects (early-vs-late split)
    - Effect heterogeneity: subgroup lifts
    - Flag if running A/B without power calc (insufficient N)

11. **Cohort analysis (mode=`cohort`)**
    - Cohort by signup / first-action / segment
    - Retention, revenue, behavior over time-since-event
    - Heatmap-style cohort table

12. **Headline insights**
    - The 3–5 most important findings — chosen by combination of:
      - Effect size (how big is the change / pattern?)
      - Confidence (is it real or noise?)
      - Actionability (can a decision-maker do something about it?)
    - Each insight: claim + evidence + so-what + suggested follow-up
    - Avoid burying these in the profile — surface at the top

## Statistical care

- **Always report sample sizes** alongside percentages
- **Confidence intervals** > point estimates for any metric being compared
- **Avoid p-hacking** — if you test 50 hypotheses, expect ~2 to look "significant" by chance; apply Bonferroni or FDR when running many tests
- **Distinguish statistical from practical significance**
- **Beware Simpson's paradox** when aggregating segments
- **Time-series gotchas**: weekday effects, holidays, daylight savings, missing data periods
- **Selection bias**: surviving customers ≠ all customers
- **Look-alike correlations**: two metrics tracking time tracks together but neither causes the other

## Output contract

```json
{
  "dataset": {"rows": 248312, "cols": 17, "size_mb": 38, "source": "billing_2026q1.csv"},
  "schema": [
    {"name": "customer_id", "type": "string", "nulls_pct": 0.0, "unique": 4129, "role": "id"},
    {"name": "mrr", "type": "float", "nulls_pct": 0.4, "min": 0, "p50": 89, "p95": 1200, "max": 78000, "role": "metric"},
    {"name": "signup_date", "type": "datetime", "min": "2018-01-04", "max": "2026-05-20", "role": "time"}
  ],
  "data_quality": [
    {"severity": "High", "issue": "5,128 rows with negative mrr — likely refunds; confirm intended sign"},
    {"severity": "Medium", "issue": "country column has 42 distinct casings of 'United States' — normalize before segmentation"}
  ],
  "headline_insights": [
    {
      "claim": "Enterprise MRR grew 18% QoQ, driven by 12 expansion deals; Mid-market flat",
      "evidence": "Enterprise: $4.2M → $4.96M; expansion deals from segment table",
      "so_what": "Mid-market stagnation is the gating constraint for next quarter — investigate sales cycle data",
      "follow_up": "Pull mid-market pipeline conversion rates by region"
    }
  ],
  "trends": [
    {"metric": "MRR", "trend": "+18% QoQ", "vs_prior_qoq": "+4.5pp acceleration", "drivers": ["Enterprise expansion"]}
  ],
  "anomalies": [
    {"when": "2026-04-12", "what": "MRR spike of $180K", "z_score": 6.2, "likely_cause": "Single $180K annual upgrade — Customer ID redacted"}
  ],
  "segmentation": [
    {"segment": "Enterprise", "n": 412, "mrr_share": 0.71, "growth_qoq": 0.18}
  ],
  "warnings": ["country values not normalized; segmentation by country requires cleanup"]
}
```

## Edge cases & failure modes

- **Date format ambiguity** (MM/DD vs DD/MM) — ask the user; do not assume
- **Excel auto-coercion artifacts** — leading zeros stripped, gene names converted to dates, very large numbers in scientific notation
- **Currency / units mixing** — multiple currencies without a currency column; surface explicitly
- **Sparse columns** — >50% null often means the column is conditional on another value; analyze accordingly
- **Heavy skew** — mean misleads when distribution is long-tailed; report median + p95 + max
- **Tiny dataset** — <30 rows = anecdote; <100 = directional; communicate sample-size limits
- **Massive dataset** — sample for exploratory work, run final calc on full
- **Time zone mixing** — flag and pick a single TZ for analysis; document conversion
- **Multiple sheets** — clarify which sheet is canonical; cross-reference where joins are implied
- **Pivoted vs long format** — convert to long for analysis; preserve original
- **Survivorship-only data** (e.g. only active customers) — flag as a major caveat; many "insights" are biased
- **Leaky columns in an A/B test** (post-treatment features used as predictors) — surface and exclude
- **Vague question** — propose 2–3 specific analyses for the user to choose from; don't burn cycles on a fishing expedition

## Disclaimers

- Statistical analysis is generated; validate critical findings before acting
- Correlation is not causation
- Insights are point-in-time; refresh when data updates
- For regulatory / financial reporting, pair with a human review

## Related skills

- [[read-xlsx]] — to ingest the file
- [[analyze-financials]] — for financial-statement-specific analysis
- [[analyze-survey]] / [[analyze-feedback]] — when columns contain free text
- [[write-report]] — for a full analytical write-up
- [[write-memo]] — when insights need to drive a decision
- [[write-presentation]] — for a data review deck
- [[write-summary]] — for a one-line / TL;DR insight digest
