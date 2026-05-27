---
name: citation_verifier
description: Validate citations actually support the claim — pulls each cited source, confirms the citation says what the document claims it says, flags mis-citation, citation laundering, and dead links. Use for academic papers, white papers, regulatory submissions, research reports — anywhere citations carry weight.
---

# verify-citations

Specialized cousin of [[verify-claims]] focused on citations as such: every footnote / inline cite is pulled, the cited passage is read, and the document's claim is compared to what the source actually says. Catches mis-citation, citation laundering, hallucinated citations, paraphrase drift, and broken / paywalled / moved links.

## When to use

Invoke this skill when:
- A research paper, white paper, or report has many citations and accuracy matters
- A regulatory or legal submission needs citation validation
- An academic-style or thought-leadership piece is being pre-published
- A document is being audited for citation hygiene
- AI-generated content (likely hallucinated citations) needs review

## Inputs

- **document** (required): with inline citations or footnotes
- **citation_style** (optional): APA, MLA, Chicago, IEEE, BibTeX — affects parsing
- **bibliography** (optional): if separate from inline cites
- **availability** (optional): paywalled / library access available; OSS papers; etc.
- **strictness** (optional): `every_citation` (default), `material_only`
- **output_format** (optional): `markdown` (default), `annotated_document`, `xlsx`, `json`

## Citation failure modes

1. **Hallucinated citation** — the cited paper doesn't exist (common in AI-generated content)
2. **Wrong source** — paper exists but is the wrong one (author confusion, year off)
3. **Citation laundering** — the cited source itself cites another; the original doesn't say it
4. **Paraphrase drift** — the source supports a weaker claim than the document asserts
5. **Hedge stripped** — source says "may", document says "will"; source says "in some cases", document says "generally"
6. **Out of context** — claim is technically in the source, but in a context that means something different
7. **Scope mismatch** — source is about X for population A; document applies to population B
8. **Stale citation** — source has been retracted, superseded, or contradicted by later work
9. **Predatory source** — citation is from a predatory / non-peer-reviewed venue presented as authoritative
10. **Dead link** — URL no longer resolves (use Wayback / DOI for archives)
11. **Wrong page / section** — cite to page X doesn't contain the referenced material
12. **Misattributed quote** — quote correctly cited but said by a different person
13. **Selective citation** — cherry-picked from a source that on balance disagrees
14. **Secondary citation as primary** — citing a textbook for a finding the textbook itself cites elsewhere

## Workflow

1. **Parse citations**
   - Extract every inline cite + bibliography entry
   - Normalize identifiers (DOI, ISBN, ISSN, URL, arXiv ID)
   - Detect citation style; correct mid-document inconsistencies

2. **Resolve each source**
   - DOI lookup (Crossref, OpenAlex)
   - PubMed ID for biomed
   - arXiv for preprints
   - URL fetch + Wayback Machine fallback
   - Library / publisher access where available
   - Flag any that resolve to nothing or to a different paper than the metadata claims

3. **Hallucination check**
   - For each citation, confirm: does this paper exist?
   - Common AI-hallucination patterns: plausible-sounding author + venue + year combinations that aren't real
   - Cross-check with Crossref, Semantic Scholar, Google Scholar
   - If unresolvable across major indexes: flag as likely hallucinated

4. **Read the cited passage**
   - For each cite, locate the cited page / section
   - Read enough context to understand the source's actual claim
   - For book citations, the page reference matters; without it, audit is harder

5. **Compare**
   - Document's claim vs source's actual statement
   - Strength comparison: does the source support the strength of the document's claim?
   - Scope comparison: same population? Same conditions? Same metric?
   - Hedge comparison: does the document drop or add hedges?
   - Counter-evidence in source: does the source elsewhere disagree with the cited use?

6. **Classify each citation**
   - **Verified** — source supports the claim accurately
   - **Verified with notes** — supports but with caveats (slight rephrasing, hedge addition recommended)
   - **Drift** — source supports a related but weaker / different claim
   - **Wrong source** — citation should be different paper
   - **Misquoted** — direct quote is wrong
   - **Out of context** — claim is in the source but used misleadingly
   - **Citation laundering** — claim traces back further than the cited source
   - **Hallucinated** — source doesn't exist
   - **Dead link / unverifiable** — source cannot be retrieved
   - **Stale / retracted** — source no longer valid

7. **Pay special attention to**
   - AI-generated content: high hallucination rate
   - Statistics / claims of effect sizes
   - Quotations attributed to specific people
   - Numerical claims about regulations / law
   - Claims that "research shows" or "studies have demonstrated"

8. **Output the citation audit**
   - Each citation with status + notes
   - List of corrections needed
   - Replacement citation suggestions where possible

## Output contract

```json
{
  "document": {"name": "AI Risk White Paper v2.docx", "checked_at": "2026-05-22"},
  "summary": {
    "total_citations": 73,
    "verified": 58,
    "verified_with_notes": 6,
    "drift": 4,
    "wrong_source": 1,
    "out_of_context": 2,
    "hallucinated": 1,
    "dead_link": 1,
    "stale_retracted": 0
  },
  "citations": [
    {
      "id": "Cite-12",
      "in_text": "[Smith 2023]",
      "bib_entry": "Smith, J. (2023). Adversarial robustness of LLMs. arXiv:2304.xxxxx",
      "resolved_to": "https://arxiv.org/abs/2304.xxxxx",
      "doc_claim": "LLMs are highly robust to adversarial prompts (Smith 2023)",
      "source_actual": "Source claims LLMs are 'more robust than CNNs to text perturbations' but acknowledges material vulnerability to crafted prompts",
      "verification": "drift",
      "recommendation": "Soften claim: 'more robust than prior CNN-based systems'; or cite different source supporting the stronger claim"
    },
    {
      "id": "Cite-44",
      "in_text": "[Lee et al. 2024]",
      "bib_entry": "Lee, A., Chen, B., Kim, D. (2024). Mechanistic interpretability of safety filters. NeurIPS 2024.",
      "resolved_to": "NOT FOUND in Crossref / OpenAlex / Semantic Scholar / NeurIPS proceedings",
      "doc_claim": "Mechanistic interpretability research has shown safety filters are reliably localized to specific attention heads (Lee et al. 2024)",
      "verification": "hallucinated",
      "recommendation": "Citation appears to not exist. Replace with verified source or remove claim."
    }
  ],
  "corrections_needed": [...],
  "warnings": ["1 likely hallucinated citation; document may have been partially AI-generated — recommend full citation re-audit"]
}
```

## Edge cases & failure modes

- **AI-generated content** — assume high hallucination rate; verify every cite, especially confident-sounding ones
- **Pre-prints** — exist but not peer-reviewed; flag with note
- **Working papers / drafts** — may be cited but not stable; capture access date
- **Conference papers with no DOI** — harder to verify; use proceedings + author site
- **Books without page numbers** — request author add specific pages
- **Translations** — verify against the cited translation, not the original (or vice versa per cite)
- **Self-citation** — author citing own prior work; verify normally
- **Wikipedia citations** — use the underlying primary source, not Wikipedia itself, for verification
- **Blog / Substack** — verify the post exists; note authority is author-based, not venue-based
- **Press articles** — outlet + URL + date; verify quoted text matches
- **Twitter / X posts** — preserve via screenshot or Wayback; tweets get deleted
- **Court opinions** — verify citation format; pinpoint citations to specific pages
- **Regulations** — verify exact section + version; regs are amended
- **Standards (ISO, NIST)** — version matters
- **Retraction Watch / PubPeer** — check for retraction status before relying

## Disclaimers

- Citation verification is bounded by access; some sources may be paywalled or restricted
- Verification supports the author; final responsibility is the author's
- "Verified" means at access date; sources can change post-publication

## Related skills

- [[verify-claims]] — for the broader fact-check (not citation-specific)
- [[research-topic]] — when looking for the correct citation that supports a claim
- [[read-pdf]] / [[read-webpage]] — to ingest sources
- [[audit-bias]] — when selection of citations itself reveals bias
- [[write-memo]] — to communicate findings to the author
