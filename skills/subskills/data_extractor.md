---
name: data_extractor
description: Pull structured data from unstructured documents into tables — invoices, contracts, resumes, reports, web pages, emails. Define a schema, and the skill extracts matching fields with provenance and confidence. Use to turn a stack of documents into a queryable dataset.
---

# extract-data

Convert unstructured / semi-structured content into a structured table or JSON, governed by a schema. Each extracted value links back to its source location with a confidence score. Designed for batch processing — turning N documents into N rows.

## When to use

Invoke this skill when:
- A stack of invoices / receipts / POs needs to become a spreadsheet
- A collection of resumes needs to become a candidate database
- A folder of contracts needs key terms tabulated (effective date, term, fees, parties)
- Web pages need product/price/SKU extraction (catalog scraping)
- Research papers need metadata + key findings tabulated
- A long-form report needs facts extracted into a structured form for downstream analysis

For pure parsing (without schema-driven extraction), use [[read-pdf]] / [[read-docx]] / [[read-xlsx]].

## Inputs

- **sources** (required): single file or batch (folder, URL list)
- **schema** (required): field definitions — name, type, description, required/optional, validation rules
- **mode** (optional): `strict` (only extract what's defined) vs `+enrichment` (extract schema + add useful adjacent facts)
- **provenance** (optional): include source location (page, line, bbox, URL) per field — default true
- **confidence_threshold** (optional): values below this confidence flagged for review
- **output_format** (optional): `xlsx` (default for batch), `csv`, `json`, `parquet`

## Schema definition

For each field, define:
- `name` (snake_case)
- `type`: `string`, `number`, `integer`, `boolean`, `date`, `datetime`, `currency`, `enum`, `list[T]`, `object`
- `description` — natural-language hint for the extractor
- `required` — true/false; missing required = flag
- `format` — date format, currency code, regex
- `enum_values` — for enums
- `examples` — 2–3 sample values
- `derived_from` — for fields computed from others (e.g. `total_due = subtotal + tax`)

Example schema (invoice):
```yaml
fields:
  - name: invoice_number
    type: string
    required: true
    description: Unique invoice identifier
    examples: ["INV-2026-04812"]
  - name: invoice_date
    type: date
    required: true
    format: YYYY-MM-DD
  - name: vendor_name
    type: string
    required: true
  - name: vendor_address
    type: string
    required: false
  - name: line_items
    type: list[object]
    fields:
      - {name: description, type: string}
      - {name: quantity, type: number}
      - {name: unit_price, type: currency}
      - {name: line_total, type: currency}
  - name: subtotal
    type: currency
    required: true
  - name: tax_total
    type: currency
  - name: total_due
    type: currency
    required: true
    derived_from: subtotal + tax_total
  - name: currency
    type: enum
    enum_values: [USD, EUR, GBP, INR, JPY]
  - name: payment_terms
    type: string
    description: e.g. "Net 30"
```

## Workflow

1. **Validate the schema** — types coherent, enums spelled correctly, derived rules valid
2. **Ingest sources** — route through correct read-* skill; for batch, parallelize
3. **Extract per field, per document**:
   - Locate evidence (text region, table cell, web element)
   - Parse to typed value
   - Capture provenance (page, bbox, line, selector)
   - Assign confidence (high if directly stated and unambiguous; medium if inferred; low if multiple candidates)
4. **Normalize values**:
   - Dates → ISO (`YYYY-MM-DD`); flag ambiguity (DD/MM vs MM/DD) — ask user before guessing
   - Currency → numeric + ISO code (`1,234.56 USD` → `{amount: 1234.56, currency: "USD"}`)
   - Numbers → strip separators; preserve sign; flag scientific notation
   - Strings → trim whitespace; preserve original case (don't lowercase names)
   - Enums → snap to canonical; flag if unmatched
   - Booleans → handle yes/no, true/false, Y/N, 1/0
5. **Validation**:
   - Required fields present
   - Type conformance
   - Format compliance (regex, date format)
   - Derived/computed consistency (e.g. `subtotal + tax = total`)
   - Cross-field plausibility (date_end > date_start; quantity >= 0)
   - Domain rules (invoice_date not in future; tax rate in 0–30% range)
6. **Confidence calibration**:
   - High: value clearly stated, unambiguous, matches expected location
   - Medium: value inferred or multiple plausible candidates resolved
   - Low: weak evidence, OCR low quality, ambiguous source
7. **Batch output** — one row per source document; column per schema field; extra columns for provenance + confidence
8. **Review queue** — flag rows with: required fields missing, validation failures, low confidence, derived-rule conflicts

## Provenance format

Each extracted value can carry:
```json
{
  "value": "INV-2026-04812",
  "confidence": "high",
  "evidence": {
    "source_file": "invoice_001.pdf",
    "page": 1,
    "bbox": [120, 80, 320, 105],
    "text": "Invoice #: INV-2026-04812"
  }
}
```

## Output contract

```json
{
  "schema_version": "1.0",
  "n_sources": 248,
  "n_extracted": 246,
  "n_failed": 2,
  "rows": [
    {
      "_source": "invoice_001.pdf",
      "_overall_confidence": "high",
      "invoice_number": {"value": "INV-2026-04812", "confidence": "high", "evidence": {...}},
      "invoice_date": {"value": "2026-04-15", "confidence": "high"},
      "vendor_name": {"value": "Acme Supply Co.", "confidence": "high"},
      "total_due": {"value": 4827.50, "currency": "USD", "confidence": "high"}
    }
  ],
  "validation_failures": [
    {"source": "invoice_037.pdf", "field": "total_due", "issue": "Does not match subtotal + tax"}
  ],
  "review_queue": [
    {"source": "invoice_092.pdf", "reason": "vendor_name confidence low; multiple candidates"}
  ],
  "warnings": ["3 invoices had ambiguous date format; defaulted to ISO interpretation — confirm"]
}
```

## Edge cases & failure modes

- **Scanned / OCR'd source** — confidence anchored on OCR quality; route through [[read-image]] first
- **Tables spanning pages** — reassemble before extraction
- **Multiple values per field** (e.g. multiple emails) — schema allows `list[string]`
- **Synonyms / multiple labels** (e.g. "Bill To" vs "Customer" vs "Recipient") — describe in schema description
- **Foreign-language source** — extract in source language; localize via [[translate-language]] if needed
- **Free-text fields with structured data inside** (address, narrative summary) — sub-schema or accept free-text
- **Inconsistent data within source** (subtotal doesn't sum line items) — surface as validation failure, don't auto-correct
- **Currency / FX** — multiple currencies in one doc; extract as-stated; do not convert without explicit instruction
- **Date ambiguity** — ask user upfront; do not silently guess
- **Empty / blank docs** — emit row with all nulls + reason
- **Confidential / PII fields** — apply masking if extraction is for analysis (vs. record-keeping); ensure storage policy
- **Drift across batch** (template changes mid-batch) — flag if structural change detected

## Disclaimers

- Extraction is probabilistic; review low-confidence rows before downstream use
- For financial/legal/regulated extractions, human verification recommended
- Schema completeness drives extraction quality — invest in schema before batch run

## Related skills

- [[read-pdf]] / [[read-docx]] / [[read-image]] / [[read-webpage]] / [[read-email]] — ingestion
- [[clean-data]] — for normalizing the extracted rows further
- [[analyze-spreadsheet]] — for analysis once extracted
- [[verify-claims]] — to spot-check extracted facts back against sources
