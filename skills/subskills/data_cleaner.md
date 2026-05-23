---
name: data_cleaner
description: Standardize messy spreadsheets and lists — fix encodings, normalize cases, parse dates, dedupe, resolve entity variants, handle missing values, validate against rules. Use when raw data needs to become trustworthy before analysis. Produces a cleaned dataset plus a transformation log so changes are reversible and auditable.
---

# clean-data

Turn a messy spreadsheet, CSV, or list into a clean, validated dataset suitable for analysis or load to a system. Every transformation is logged so cleaning is auditable and reversible.

## When to use

Invoke this skill when:
- A CSV/Excel export has inconsistent formatting, mixed types, duplicates, or missing values
- A contact / customer / SKU list needs deduplication and standardization
- Multiple data sources need to be merged (and entities need to be resolved)
- An ETL preflight needs validation against a target schema
- A dataset is about to be loaded into a system that will reject malformed inputs

## Inputs

- **data** (required): CSV / Excel / DataFrame
- **schema_or_rules** (optional): target schema + validation rules
- **operations** (optional): subset of operations to apply (default = all relevant)
- **dedup_keys** (optional): which columns define identity for deduplication
- **entity_resolution** (optional): fuzzy match for company / person / address fields
- **output_format** (optional): `csv` / `xlsx` / `parquet` + transformation log

## Standard cleaning operations

1. **Encoding & character normalization**
   - Detect & convert to UTF-8
   - Replace smart quotes, em-dashes, non-breaking spaces with ASCII equivalents (or preserve consciously)
   - Strip BOMs
   - Normalize Unicode (NFC) for accented characters

2. **Whitespace & casing**
   - Trim leading/trailing whitespace
   - Collapse internal whitespace (double spaces → single)
   - Standardize case per column type (emails lowercase; names title-case; codes uppercase)

3. **Type coercion**
   - Numbers: strip thousands separators; convert "(123)" accounting style to negative; parse percentages
   - Dates: parse with explicit format (ask if ambiguous); convert to ISO
   - Booleans: Y/N, Yes/No, 1/0, true/false → bool
   - Currencies: split `$1,234.56` into `amount=1234.56, currency=USD`

4. **Missing-value handling**
   - Standardize missing markers (`""`, `"-"`, `"N/A"`, `"null"`, `"#N/A"`) → null
   - Per column policy: leave null / fill default / fill from another column / forward-fill / fail
   - Distinguish "unknown" from "not applicable" if column allows it

5. **Deduplication**
   - Full-row duplicates: drop with count log
   - Key-based duplicates: surface for resolution (keep newest? merge? keep both?)
   - Fuzzy duplicates: flag candidates above similarity threshold (Levenshtein, Jaro-Winkler, token-set ratio)

6. **Entity resolution / canonicalization**
   - Company name normalization: `Acme Corp` = `Acme Corporation` = `ACME, Inc.`; strip suffixes (`, Inc.`, `LLC`, `Ltd.`) when matching; preserve original
   - Country / state codes: ISO 3166; resolve free-text country names ("USA" / "United States" / "US")
   - Currency codes: ISO 4217 (`$` → `USD` requires context)
   - Phone numbers: E.164 (`+1XXXXXXXXXX`)
   - Email: lowercase, validate format, flag obvious mistakes (no `@`, missing TLD)
   - Addresses: structured parts (street / city / state / postal / country); pass through verified geocoder if available
   - Dates: ISO; flag impossible dates (Feb 30, future birthdates)

7. **Validation**
   - Required columns present
   - Type conformance
   - Range checks (age 0–120; pct 0–100; quantity >= 0)
   - Regex format (postal, SSN, phone, email)
   - Cross-column rules (end_date >= start_date)
   - Lookup checks (country in ISO list; currency in active set)
   - Domain rules (per provided schema)

8. **Outlier handling** — flag, don't auto-drop
   - Numeric: IQR or Z-score outliers
   - Categorical: rare values (frequency < threshold)
   - Surface for review; keep in data with flag column

9. **Column reordering / renaming**
   - Snake_case standardization
   - Drop columns marked as un-needed
   - Reorder per schema

10. **Format consistency**
    - Phone format across rows
    - Currency display
    - Date display
    - Multi-value cells (e.g. `"tag1, tag2"`) → split into list or normalize separator

## Workflow

1. **Profile first** — see [[analyze-spreadsheet]] mode=`profile`
2. **Show the user what's planned** — list operations + sample diffs; get OK before applying (especially destructive ones like deduplication)
3. **Apply transformations in deterministic order** — encoding → type → whitespace → missing → dedup → entity res → validation
4. **Per row, per column**: log every change (original value → new value → rule applied)
5. **Validate** — re-run rules against cleaned data
6. **Output two files**: cleaned data + transformation log
7. **Reversibility** — log enables reconstructing original; never silently lose data

## Output contract

```json
{
  "input": {"rows": 12480, "cols": 17},
  "output": {"rows": 11932, "cols": 18},
  "operations_applied": [
    {"op": "encoding", "summary": "Converted 12 cells from cp1252 to UTF-8"},
    {"op": "trim_whitespace", "summary": "Trimmed 4,812 cells"},
    {"op": "parse_dates", "summary": "Parsed 'invoice_date' column; 22 unparseable (flagged)"},
    {"op": "dedup", "summary": "Removed 548 full-row duplicates"},
    {"op": "company_canonical", "summary": "Resolved 'Acme*' variants to 'Acme Corp' (1,012 rows)"}
  ],
  "validation_failures": [
    {"row": 4827, "column": "email", "value": "alice@@example.com", "rule": "email_format"}
  ],
  "outliers_flagged": [...],
  "transformation_log_path": "transformations.csv",
  "warnings": ["Date format ambiguous; user confirmed MM/DD/YYYY"]
}
```

## Edge cases & failure modes

- **Ambiguous date formats** — never silently guess; ask
- **Lossy encoding** — flag any character that can't round-trip
- **Aggressive deduplication risk** — fuzzy matching can collapse legitimately distinct entities (e.g. two Acmes); never auto-merge without confirmation
- **Country / state name collisions** — Georgia (country) vs Georgia (US state); use context
- **Phone numbers without country** — flag; default to a country only with user permission
- **Personal names** — middle names, titles, suffixes, hyphens, non-Latin scripts; preserve original alongside normalized
- **Addresses across countries** — schemas differ (postal code formats, state/province names); use country-aware parsing
- **Right-to-left text in mixed columns** — preserve direction
- **Outliers that are real** — fraud detection cares about outliers; do not drop without review
- **Free-text fields** — many "messy" columns are intentionally free-text; ask before structuring
- **PII handling** — apply data-handling policies; do not log full PII in transformation log if log will be shared
- **GDPR / data minimization** — clean isn't a license to retain extra data
- **Pre/post comparison** — produce row counts + null counts + uniques per column before/after, for sanity

## Disclaimers

- Cleaned data should be reviewed against source before high-stakes use
- Entity resolution can produce false merges; review fuzzy matches
- Transformation log enables rollback — preserve it

## Related skills

- [[analyze-spreadsheet]] — to profile before cleaning
- [[extract-data]] — for schema-driven extraction (often run before clean)
- [[read-xlsx]] — for ingestion
- [[verify-claims]] — for spot-checking cleaned values back against source
