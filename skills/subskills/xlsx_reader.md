---
name: xlsx_reader
description: Parse spreadsheets across multiple sheets — values, formulas, named ranges, data validations, pivot tables, charts, and conditional formatting. Use when the user supplies .xlsx/.xlsm/.xls/.csv/.tsv/.ods and wants the data extracted, summarized, or transformed. Preserves formulas and calculation context so downstream tools can recompute.
---

# read-xlsx

Parse Excel and other spreadsheet formats while preserving every layer of meaning: raw cell values, evaluated values, formulas, named ranges, data types, formatting hints, and embedded objects.

## When to use

Invoke this skill when:
- The user supplies a `.xlsx`, `.xlsm`, `.xls`, `.xlsb`, `.csv`, `.tsv`, or `.ods` file
- The user asks to "read", "analyze", "summarize", "join", "pivot", "extract", or "convert" spreadsheet data
- A workflow needs structured tabular data, ideally with formulas preserved
- Downstream tasks need named ranges, defined tables, or pivot caches

## Inputs

- **file_path** (required): absolute path to a spreadsheet file
- **sheets** (optional): sheet name(s) or index list. Default = all sheets.
- **range** (optional): A1-style range, e.g. `"Sheet1!A1:D100"`. Default = used range per sheet.
- **mode** (optional): `values` (default), `formulas`, `both`, `metadata`, `all`
- **output_format** (optional): `json` (default), `csv`, `markdown`, `parquet`
- **evaluate_formulas** (optional): `true`/`false` — recalculate via `openpyxl`+`formulas` lib or `libreoffice`

## Extraction targets

1. **Cell values** — typed (number, string, boolean, date, error)
2. **Formulas** — as text, with A1 references preserved; optionally evaluated
3. **Sheet structure** — sheet names, visibility (visible/hidden/very hidden), tab color
4. **Named ranges** — workbook-scoped and sheet-scoped
5. **Defined tables** — table name, range, columns, totals row
6. **Data validations** — list, range, custom rules
7. **Conditional formatting** — rule type, range, format
8. **Pivot tables & caches** — source range, fields, filters, summary
9. **Charts** — type, series ranges, axis titles
10. **Merged cells** — origin and span
11. **Comments / notes** — author, anchor cell, text
12. **External links** — link to other workbooks, websites
13. **Hidden rows/columns and frozen panes**
14. **Workbook metadata** — author, last modified, calculation mode

## Workflow

1. **Pick the parser**
   - `.xlsx`/`.xlsm`: `openpyxl` (full fidelity, formulas, charts, validations)
   - Large `.xlsx`: `python-calamine` (Rust, fast, read-only) or `openpyxl` read-only mode
   - `.xls` (binary): `xlrd==1.2.0` or convert via LibreOffice
   - `.xlsb` (binary): `pyxlsb`
   - `.csv`/`.tsv`: `pandas.read_csv` with explicit `dtype`/`encoding`
   - `.ods`: `odfpy` or `pandas.read_excel(engine='odf')`
   - Need to recompute formulas: `libreoffice --headless --calc --convert-to xlsx` (full Excel-compatible eval) or `formulas` Python lib

2. **Read in two passes**
   - Pass 1: `data_only=True` → evaluated values (what Excel last cached)
   - Pass 2: `data_only=False` → formulas as text
   - Mode `both` returns a dict `{value, formula}` per cell

3. **CSV / TSV care**
   - Sniff delimiter (`csv.Sniffer`)
   - Detect encoding (`chardet`); default to UTF-8, fall back to `cp1252` for legacy
   - Preserve leading zeros (read as string), don't coerce dates unless asked
   - Quote handling: `csv.QUOTE_MINIMAL` round-trip safe

4. **Tables & ranges**
   - Defined tables: `worksheet.tables` → name, range, header row, totals
   - Named ranges: `workbook.defined_names` → resolve to absolute references

5. **Pivot tables**
   - Pivot definitions live in `xl/pivotTables/`; source data in `xl/pivotCache/`
   - Extract source range, row/column/value fields, current filters

6. **Charts**
   - `worksheet._charts` → type + series; resolve series formulas to data ranges

7. **Output**
   - Default `json` preserves typing; arrays of `{cell, row, col, value, formula, type}` per non-empty cell, OR row-major arrays per sheet
   - `markdown`/`csv` flatten to values only

## Example commands

```bash
# Quick CSV peek
python -c "import pandas as pd; print(pd.read_csv('input.csv').head(20))"

# Full xlsx with formulas
python -c "
import openpyxl
wb_v = openpyxl.load_workbook('input.xlsx', data_only=True)
wb_f = openpyxl.load_workbook('input.xlsx', data_only=False)
for name in wb_v.sheetnames:
    sv, sf = wb_v[name], wb_f[name]
    for r in range(1, sv.max_row+1):
        for c in range(1, sv.max_column+1):
            v, f = sv.cell(r,c).value, sf.cell(r,c).value
            if v is not None or f is not None:
                print(name, sv.cell(r,c).coordinate, repr(v), repr(f))
"

# Recompute formulas via LibreOffice
libreoffice --headless --calc --convert-to xlsx input.xlsx
```

## Output contract

```json
{
  "metadata": {"author": "...", "last_modified": "...", "calc_mode": "automatic"},
  "named_ranges": [{"name": "TaxRate", "ref": "Sheet1!$B$2"}],
  "sheets": [
    {
      "name": "Sheet1",
      "rows": [["Header1","Header2"],[1,"=A2*2"]],
      "tables": [{"name": "Sales", "range": "A1:D10"}],
      "validations": [],
      "comments": [{"cell": "B3", "author": "Alice", "text": "..."}],
      "merged": ["A1:B1"],
      "hidden": {"rows": [], "cols": []}
    }
  ],
  "pivots": [],
  "charts": []
}
```

## Edge cases & failure modes

- **Password-protected** — ask the user for the password
- **Mixed types in a column** (Excel quirk) — preserve per-cell typing; do not coerce
- **Date serialization** — Excel stores dates as floats; convert using sheet's epoch (1900 vs 1904)
- **`#REF!`, `#VALUE!`, `#N/A`** errors — preserve in output as `{type: "error", value: "#REF!"}`
- **Circular references** — flag with `calculation_properties.iterativeCalculation`
- **Very large workbooks (>1M cells)** — use streaming read-only mode; warn about memory
- **External links** — record but do not silently resolve; warn the user
- **Macros (`.xlsm`)** — extract VBA via `oletools.olevba` only if the user asks (security-sensitive)
- **Multiple encodings in one CSV** — rare; surface as error rather than guess

## Related skills

- [[read-pdf]] — when tables come from a PDF export
- [[read-docx]] — embedded tables in Word docs
- [[read-pptx]] — chart-backing spreadsheets in decks
- [[read-image]] — OCR of screenshotted spreadsheets
