---
name: document_comparator
description: Semantic diff between two versions of a document — what changed in meaning, not just in characters. Surfaces additions, deletions, clause moves, materiality of changes, and changes that may need legal/comms/SME review. Use for contract redlines, policy revisions, spec changes, draft iterations.
---

# compare-documents

Produce a meaningful comparison between two documents — beyond a character-level diff, this skill identifies what changed in substance: added obligations, deleted protections, reordered sections, definition changes, and material vs cosmetic edits.

## When to use

Invoke this skill when:
- Two versions of a contract / policy / spec / report need comparison
- A counterparty has returned redlines and the user needs to understand what's substantively different
- A regulator has amended a regulation and the impact needs analysis
- Multiple draft iterations need consolidating
- A vendor has updated their ToS and the customer needs to know what changed

## Inputs

- **doc_a** (required): "before" version (file or text)
- **doc_b** (required): "after" version
- **mode** (optional): `redline` (default — show every change with context), `material_only` (filter cosmetic), `summary` (1-page roll-up), `clause_map` (track each clause through versions)
- **document_type** (optional): `contract`, `policy`, `spec`, `report`, `code`, `general` — drives materiality rules
- **focus** (optional): specific sections / topics to emphasize
- **output_format** (optional): `markdown` (default), `docx` (with tracked changes), `html` (side-by-side), `json`

## Extraction targets

1. **Additions** — new sections, sentences, clauses, definitions
2. **Deletions** — removed content (preserve so user can see what was lost)
3. **Modifications** — changed wording within a kept section; classify:
   - Cosmetic (whitespace, formatting, punctuation, capitalization)
   - Style (synonym swaps, sentence restructure with same meaning)
   - Material (meaning change: scope, obligation, threshold, timing, party, amount)
4. **Moves** — content relocated (same clause, different section)
5. **Renumbering / restructuring** — section ordering changed
6. **Definition changes** — defined terms added, removed, or scope adjusted
7. **Cross-reference impacts** — when section N becomes section M, every "see Section N" reference now refers elsewhere
8. **Asymmetric materiality** — same edit may favor party A and harm party B; flag both lenses

## Workflow

1. **Normalize both versions** — same encoding, line endings, whitespace; preserve numbering
2. **Structural alignment** — detect section boundaries; pair sections across versions even if numbering shifted
3. **Detect moves** — find content blocks present in both with different positions
4. **Diff within paired sections** — sentence-level then word-level
5. **Classify each change**:
   - Cosmetic: punctuation, whitespace, capitalization, font (skip in summary)
   - Style: meaning-preserving rephrasing (flag at lower severity)
   - Material: changes that alter who does what, when, for how much, under what conditions
6. **Materiality scoring** — for contracts/policies, apply [[analyze-contract]] / [[analyze-policy]] rules
7. **Definition tracking** — every defined term and its scope; flag where definitions changed even if the change is one word
8. **Cross-reference scan** — list every internal cross-reference; verify each still resolves correctly
9. **Side effects** — when section A says "subject to Section B", and Section B changed materially, flag the chain
10. **Render**:
    - Markdown: clean diff with `+` / `-` markers, change classifications inline
    - DOCX with tracked changes: human-readable in Word
    - HTML side-by-side: visual scan
    - JSON: machine-actionable

## Materiality rules (defaults)

| Document type | Material changes flagged for review |
|---|---|
| Contract | Fees, term, IP, liability, indemnity, termination, governing law, defined terms |
| Policy | Obligations, timelines, penalties, scope, definitions |
| Spec | Behavior, contracts, error handling, performance targets, breaking changes |
| Report | Numbers, conclusions, recommendations, sources |
| Code | Logic, API surface, error handling, breaking changes |

## Output contract

```json
{
  "doc_a": "Vendor MSA v2.0.docx",
  "doc_b": "Vendor MSA v2.1.docx",
  "summary": {
    "total_changes": 47,
    "material": 12,
    "style": 28,
    "cosmetic": 7,
    "added_sections": 1,
    "deleted_sections": 0,
    "renumbered": 3
  },
  "headline_changes": [
    {
      "severity": "Material",
      "section_a": "§ 8.2 Liability Cap",
      "section_b": "§ 8.2 Liability Cap",
      "summary": "Cap reduced from 24 months of fees to 12 months",
      "before": "shall not exceed twenty-four (24) months of fees paid",
      "after": "shall not exceed twelve (12) months of fees paid",
      "lens": {"customer": "negative", "vendor": "positive"}
    }
  ],
  "definition_changes": [
    {"term": "Affiliate", "change": "Scope narrowed; 'controlled by' threshold raised from 25% to 50%"}
  ],
  "cross_reference_impacts": [
    {"reference_in_b": "§ 12.3", "issue": "Now points to Termination, was previously Notices in v2.0"}
  ],
  "moves": [{"content": "Force Majeure clause", "from": "§ 19", "to": "§ 14"}],
  "render_paths": {"markdown": "...", "docx_tracked": "..."},
  "warnings": []
}
```

## Edge cases & failure modes

- **Reformatted documents** — same content, different structure; align by content not numbering
- **Wholesale rewrites** — when most text changed, diff is noisy; switch to mode=`material_only` or section-by-section summary
- **Different file formats** — convert to common format first via [[transform-format]]
- **Tracked changes already in source** — accept changes first to get current state, then diff
- **OCR-introduced noise** — both docs OCR'd separately may show false diffs; normalize aggressively
- **Translation differences (cross-language)** — different skill; use [[translate-language]] then compare in one language
- **Code files** — use language-aware diff tools (`git diff`, AST diff) rather than text diff
- **Spreadsheets** — cell-level diff; chain with [[analyze-spreadsheet]]
- **Slides** — pair slides by index + title; per-slide diff
- **Image-only PDFs** — OCR first; expect some false positives in diff
- **Different defined-term lists** — terms removed in B but still used = error; flag

## Disclaimers

- Material classification is heuristic; for contracts, recommend legal review
- Cosmetic vs style distinction can be subjective
- A "no material change" verdict requires verification for high-stakes use

## Related skills

- [[analyze-contract]] — when document is a contract; layer materiality from playbook
- [[analyze-policy]] — when document is a regulation/policy
- [[read-pdf]] / [[read-docx]] — to ingest
- [[transform-format]] — to normalize formats before diffing
- [[write-memo]] — for the change-impact memo to leadership
