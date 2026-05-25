---
name: claim_verifier
description: Fact-check a document against sources — verify every quantitative and factual claim, cross-reference with primary sources, flag unsupported or contradicted assertions, and produce a verification report. Use before publishing reports, decks, press releases, or testimony where being wrong is costly.
---

# verify-claims

Systematically check every factual claim in a document against primary sources. Goes claim-by-claim; never accepts the document's own citations on faith. Output is a verification report identifying confirmed, contradicted, and unverifiable claims plus recommended corrections.

## When to use

Invoke this skill when:
- A report / deck / press release / external statement needs fact-checking before publishing
- A board pack or regulatory filing needs verification
- A research output is being prepared for media or testimony
- A controversial claim needs independent verification
- A prior published document is being audited (e.g. were our Q3 numbers stated correctly?)

## Inputs

- **document** (required): the artifact to verify; route through [[read-pdf]] / [[read-docx]] / [[read-webpage]]
- **sources_in_document** (optional): cited sources in the document itself
- **additional_sources** (optional): primary sources to cross-check against
- **focus** (optional): specific claim types (numbers / dates / quotes / names / methodology / external attributions)
- **strictness** (optional): `evidence_required` (default — every claim must have a verified source), `due_diligence` (focus on material claims), `quick_check` (high-stakes claims only)
- **output_format** (optional): `markdown` (default), `annotated_document`, `xlsx` (claim register), `json`

## Claim taxonomy

For each claim in the document, classify:

1. **Quantitative** — numbers, percentages, dates, dollar amounts, counts
2. **Attributive** — "X said Y", "Acme acquired Beta", "the CEO announced"
3. **Causal** — "X caused Y", "because of Z, A happened"
4. **Predictive** — "we expect", "will grow to", "by 2030"
5. **Definitional** — "this is", "X is defined as"
6. **Methodological** — "based on a survey of N", "using framework X"
7. **Comparative** — "more than", "the largest", "ranked #1"
8. **Aspirational / commitment** — "we will", "we commit to"

## Verification standards by claim type

| Claim type | Standard |
|---|---|
| Quantitative | Primary source; numbers must reconcile to source within material rounding |
| Attributive | Verifiable utterance (transcript, filing, statement); paraphrase OK if accurate |
| Causal | Source supports causal link (correlation ≠ causation); flag inferential leaps |
| Predictive | Source is the predictor; future predictions are not "facts" — label as forecasts |
| Definitional | Authoritative source (regulator, dictionary, standards body) |
| Methodological | Source describes the methodology accurately |
| Comparative | Source ranks / measures in the cited dimension; "the largest" needs definition (revenue? employees?) |
| Commitment | Doc is the source; check internal consistency with prior commitments |

## Workflow

1. **Inventory claims**
   - Read the document and enumerate every factual assertion
   - Tag with type from taxonomy
   - Identify the cited source for each (if any)

2. **Categorize material vs. trivial**
   - Material: claims that change reader behavior, decisions, beliefs about competence
   - Trivial: incidental facts where wrong wouldn't matter
   - Focus verification effort on material; spot-check trivial

3. **Verify each material claim**
   - Pull the cited source (or independent source if no cite)
   - Compare: does the source actually support this claim?
   - Check rounding, scope, time period, units, currency
   - Check for selective quotation (cherry-picked numbers without context)
   - Check for outdated source

4. **Categorize each claim**:
   - **Verified** — supported by primary source
   - **Verified with notes** — supported but with caveats (rounding, scope adjustment, etc.)
   - **Unsupported** — claim cited a source that doesn't actually say this (citation laundering)
   - **Contradicted** — source says something different
   - **Unverifiable** — no source given, none found
   - **Stale** — once true, no longer accurate
   - **Misleading** — technically true but framed to suggest a different conclusion

5. **Pay attention to common failure modes**:
   - Numbers transposed or mis-rounded
   - Date ambiguity (FY vs CY; "2024" meaning fiscal 2024 ending mid-calendar)
   - Aggregation errors (sum of segments ≠ reported total)
   - Quote attribution shifted from one speaker to another
   - "Studies show" without specific study
   - Comparison to selectively chosen baseline
   - Time-period mismatch (claim for one period; figures for another)
   - Currency / units mixed
   - Hedged source → asserted claim ("may" → "will")
   - Single-source claims treated as broad consensus

6. **Cross-reference for triangulation**
   - Important quantitative claims: 2+ independent sources where possible
   - Industry-standard data: check against benchmarks
   - Internal claims (revenue, headcount): check against canonical system of record

7. **Flag claims that need owner verification**
   - Some claims only the org itself can verify (own metrics, own commitments)
   - Direct to source-of-truth owner

8. **Output the verification report**
   - Document-annotated version showing each claim's status
   - Claim register with source links and verification notes
   - Recommended corrections
   - Severity ranking of issues
   - List of claims to drop, modify, or substantiate before publication

## Output contract

```json
{
  "document": {"name": "Q4 Investor Update v3.docx", "version": "v3", "checked_at": "2026-05-22"},
  "summary": {
    "total_claims": 84,
    "verified": 71,
    "verified_with_notes": 6,
    "unsupported": 3,
    "contradicted": 2,
    "unverifiable": 2,
    "material_issues": 4
  },
  "claims": [
    {
      "id": "C-001",
      "page": 3,
      "claim_text": "Revenue grew 24% YoY to $412M in FY2025",
      "type": "quantitative",
      "material": true,
      "doc_source": "10-K FY2025 p. 14",
      "verification": "verified",
      "notes": "10-K p. 14 confirms $411.7M; doc rounds to $412M — acceptable"
    },
    {
      "id": "C-014",
      "page": 6,
      "claim_text": "We are the #1 vendor in mid-market CDP by customer count",
      "type": "comparative",
      "material": true,
      "doc_source": "G2 Spring 2026 ranking",
      "verification": "contradicted",
      "notes": "G2 ranks by satisfaction, not customer count. Doc misrepresents the dimension. Recommend: change to 'top-ranked in customer satisfaction' OR provide actual customer-count source"
    },
    {
      "id": "C-027",
      "page": 11,
      "claim_text": "Studies show our category will grow to $50B by 2030",
      "type": "predictive",
      "material": true,
      "doc_source": "Not cited",
      "verification": "unsupported",
      "notes": "No source cited; closest external estimates range $32B-$48B by 2030. Recommend: cite specific source and present as range"
    }
  ],
  "recommended_corrections": [
    {"page": 6, "current": "...", "proposed": "..."}
  ],
  "high_severity_issues": ["C-014", "C-027"],
  "owner_verification_needed": ["Customer count claim — confirm via internal CRM canonical source"],
  "warnings": ["Document cites analyst report ABC from 2023; figures may be stale for 2026 update"]
}
```

## Edge cases & failure modes

- **Citation laundering** — chain of A cites B cites C, and C doesn't say it; trace to primary
- **Selective quoting** — accurate quote, misleading context; flag the framing
- **Outdated authoritative source** — was true then; not true now
- **Predictive vs factual** — forecasts are not facts; label clearly
- **Internal-only sources** — claim verifiable only via internal data; assign owner to confirm
- **Anonymous / unattributable sources** — flag; weight cautiously
- **Foreign-language sources** — translate carefully; check official translations
- **Paywalled sources** — note inability to fully verify; abstract often insufficient
- **Public-figure quotes** — verify wording exactly; even slight changes matter
- **Numbers that "sound right"** — most easily missed; verify even plausible figures
- **Cumulative vs period numbers** — "total customers" vs "new customers this period"
- **Sample-size omissions** — "increased 50%" hides "from 2 to 3"; flag missing N
- **Comparable basis missing** — YoY same-store vs reported; flag
- **Press-style quotes** in marketing material — verify they're real and attributable
- **Self-superlatives** — "the leading X" needs definition and source; common red flag

## Disclaimers

- Verification is bounded by sources available; "unverifiable" means within our access, not absent
- This skill flags issues; the document author decides corrections
- For legal / regulatory / public-company filings, additional verification standards apply

## Related skills

- [[verify-citations]] — for citation-specific verification (does the citation support the claim)
- [[audit-bias]] — for framing / language bias audit
- [[research-topic]] — when verification requires deeper background research
- [[read-pdf]] / [[read-webpage]] — to ingest sources
- [[write-memo]] — to communicate findings to author / approver
