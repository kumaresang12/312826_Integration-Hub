---
name: topic_researcher
description: Deep research on any subject with citations — academic, technical, policy, scientific, historical, or business. Produces a structured literature review with claims tied to sources, weighing evidence quality, surfacing disagreements, and identifying gaps. Use when the user asks an open-ended research question that needs more than a single search.
---

# research-topic

Conduct deep research on a defined topic and produce a structured, cited brief that weighs evidence rather than collating links. Designed for research that requires reading multiple sources, evaluating quality, reconciling disagreements, and producing a defensible synthesis. Distinct from [[research-news]] (time-scoped current events) and [[research-market]] (commercial sizing).

## When to use

Invoke this skill when:
- The user asks an open-ended question that requires synthesizing multiple sources ("What does the evidence say about X?", "How does Y work?", "What's the current thinking on Z?")
- A technical decision needs grounding in literature
- A policy question needs background research
- A briefing on an unfamiliar subject is needed
- A claim needs to be verified against primary sources
- An academic-style literature review is wanted

For commercial market research use [[research-market]]; for news monitoring use [[research-news]]; for company/person/competitor specifics use the dedicated skills.

## Inputs

- **question** (required): the research question — be specific
- **purpose** (optional): `decision_support`, `learning`, `literature_review`, `fact_check`, `policy_briefing`, `technical_evaluation`
- **depth** (optional): `quick` (1–2 pages, 5–10 sources), `standard` (default, 3–6 pages, 15–30 sources), `deep` (10+ pages, 30+ sources)
- **audience** (optional): `executive`, `technical`, `academic`, `policy`, `general` — adjusts language and emphasis
- **time_horizon** (optional): how recent must sources be (e.g. "last 5 years for empirical, all-time for foundational")
- **stance** (optional): `neutral` (default, present multiple positions), `steelman_X` (best case for position X), `red_team_X` (challenge position X)
- **constraints** (optional): regions, languages, paywall policy, can/cannot consult specific sources
- **as_of_date** (optional): default = today
- **output_format** (optional): `markdown` (default), `docx`, `presentation_outline`, `json`

## Extraction targets

### Question scoping
- Restated question in precise form
- Sub-questions decomposed from the main question
- Out-of-scope clarification
- Definitions of key terms

### Findings (the analytical core)
- Claims, each with:
  - Statement
  - Supporting evidence (with citations)
  - Counter-evidence (if any)
  - Confidence level (high / medium / low)
  - Evidence quality (strong primary / single primary / secondary / opinion)
- Areas of consensus
- Areas of active disagreement
- Settled vs. contested vs. emerging

### Sources
- Primary sources (papers, court rulings, regulations, official data)
- Secondary sources (review articles, textbooks, expert commentary)
- Tertiary sources (news, blogs, encyclopedias) — used for orientation, not as authority

### Evidence-quality assessment
- For each major claim, tag the evidence type:
  - RCT / systematic review / meta-analysis (highest in empirical domains)
  - Observational study / case study
  - Expert opinion / position paper
  - Anecdote / single instance
- In non-empirical domains, adapt: peer-reviewed > pre-print > non-peer-reviewed; court ruling > legal commentary; primary text > interpretation

### Disagreements
- Where credible sources disagree, present both/all positions
- Identify the source of disagreement (data, methodology, assumptions, values)
- Avoid false balance — when consensus is strong, say so

### Gaps & uncertainties
- What the literature does not yet answer
- Where data is missing or conflicting
- Open questions worth further research

### Implications (when purpose requires)
- For `decision_support`: what does this mean for the decision?
- For `policy_briefing`: implications for policy options
- For `technical_evaluation`: implications for the technical choice

## Source playbook

| Source type | Examples | When to use |
|---|---|---|
| Academic search | Google Scholar, Semantic Scholar, OpenAlex | Empirical / scientific / academic |
| Pre-print servers | arXiv, bioRxiv, medRxiv, SSRN | Recent; flag as not peer-reviewed |
| Reviews / meta-analyses | Cochrane (medical), Annual Review series | Highest-quality syntheses |
| Government data | Statistical agencies, regulators | Authoritative empirical |
| Legal / regulatory | EDGAR, EUR-Lex, court databases | Primary text |
| Standards bodies | IEEE, ISO, IETF, W3C | Technical standards |
| Industry analyst | Gartner, Forrester, IDC | Markets; treat with skepticism on numbers |
| Encyclopedias | Wikipedia (with primary-source verification), Stanford Encyclopedia of Philosophy | Orientation; verify primary |
| News (tier 1) | Reuters, AP, FT, NYT, BBC, Bloomberg | Current events; cross-reference |
| Books | Through review/index excerpts | Foundational works |
| Expert blogs / Substacks | Domain experts with track record | Recent thinking; weight by author authority |
| Hansard / government records | Parliamentary records | Policy debate |
| Court records | PACER, BAILII, EU CURIA | Legal interpretation |

Be skeptical of: AI-generated content, predatory journals, pay-to-publish venues, secondary citations of secondary citations.

## Workflow

1. **Scope the question precisely**
   - The single biggest cause of bad research is a vague question
   - Restate in precise form; break into 3–6 sub-questions
   - Confirm scope and out-of-scope before going wide

2. **Plan source strategy**
   - For empirical questions: start with systematic reviews / meta-analyses if they exist; then primary studies
   - For policy / legal: start with primary text + authoritative commentary
   - For technical: start with standards / spec docs + foundational papers + recent advances
   - For historical: start with secondary syntheses then primary sources

3. **Cast a wide net initially**
   - 20–50 candidate sources for `standard` depth
   - Triangulate across source types — papers + reviews + commentary + data
   - Don't only quote sources you agree with; deliberately include counter-positions

4. **Evaluate each source**
   - Who wrote it? Credentials and conflicts of interest
   - When? Recency matters in fast-moving fields
   - Where published? Peer-reviewed venue / reputable publisher / self-published
   - Cited by whom? Citation count is one signal among many
   - Primary vs. secondary?
   - Reproducibility / methodology if empirical

5. **Read carefully, take structured notes**
   - For each source: claim(s) made, evidence given, scope/limits, who funded it (if relevant)
   - Don't quote abstracts as if they were findings — read the methods and results
   - Note the "shape" of the literature: are there 3 camps? Is there consensus? Is one school overrepresented?

6. **Synthesize, don't collate**
   - Group findings by claim, not by source
   - For each claim, list supporting and contradicting evidence
   - Identify where the evidence is strong vs. weak
   - State your confidence and why

7. **Handle disagreement explicitly**
   - Find the strongest version of each position (steelman)
   - Identify the actual point of disagreement (often: data interpretation, methodology, definitions, values)
   - Resist forcing a tidy consensus when none exists
   - Resist false balance when one side is fringe — note that explicitly

8. **Calibrate confidence**
   - High: strong primary evidence, replicated, consensus across credible sources
   - Medium: directional evidence, some replication, mostly aligned sources
   - Low: limited evidence, single source, contested
   - Be willing to say "we don't know"

9. **Identify gaps**
   - Explicit list of what the literature doesn't yet address
   - Distinguish: not yet studied vs. studied but inconclusive vs. studied and contested

10. **Write with citations inline**
    - Every claim that isn't common knowledge gets a citation
    - Use [Author Year] or numeric footnotes — be consistent
    - Avoid citation laundering ("studies have shown") without specific cites
    - Direct quotes sparingly; paraphrase with cite

11. **Disclose limits**
    - What you searched and what you didn't
    - Language coverage
    - Paywall exclusions
    - Recency cutoff
    - Time spent
    - Where confidence is low

## Quality bar by depth

**Quick (1–2 pages)**
- 5–10 sources
- Single-pass synthesis
- Clear "what's known / what's uncertain"
- Calibrated confidence

**Standard (3–6 pages)**
- 15–30 sources, prioritizing primary
- Section per sub-question
- Explicit handling of disagreement
- Methodology note

**Deep (10+ pages with appendix)**
- 30+ sources, weighted toward primary and reviews
- Full literature map / camps / lineage
- Evidence table per major claim
- Annotated bibliography in appendix

## Output contract

```json
{
  "question": {
    "original": "...",
    "scoped": "...",
    "sub_questions": ["...", "..."],
    "out_of_scope": ["..."],
    "key_terms": [{"term": "...", "definition": "...", "source": "..."}]
  },
  "executive_summary": "...",
  "findings": [
    {
      "id": "F-1",
      "claim": "...",
      "confidence": "high",
      "evidence_quality": "meta-analysis + multiple RCTs",
      "supporting": [
        {"source_id": "S-3", "quote_or_summary": "...", "page": "..."}
      ],
      "contradicting": [
        {"source_id": "S-9", "quote_or_summary": "..."}
      ],
      "consensus_state": "broad consensus"
    }
  ],
  "disagreements": [
    {
      "issue": "...",
      "positions": [
        {"position": "...", "proponents": ["..."], "evidence_basis": "..."},
        {"position": "...", "proponents": ["..."], "evidence_basis": "..."}
      ],
      "root_of_disagreement": "differing assumptions about ..."
    }
  ],
  "gaps_and_uncertainties": ["...", "..."],
  "implications": "...",
  "sources": [
    {
      "id": "S-1",
      "title": "...",
      "authors": ["..."],
      "year": 2023,
      "venue": "...",
      "type": "peer-reviewed",
      "url_or_doi": "...",
      "accessed": "2026-05-21",
      "evidence_weight": "high"
    }
  ],
  "methodology_note": "Searched OpenAlex, Google Scholar, and Semantic Scholar with terms X/Y/Z; 47 candidate sources screened; 24 included. Language: English. Recency cutoff: 2015-2026.",
  "limits": ["Did not search non-English sources", "Paywalled content not accessed beyond abstracts"],
  "as_of": "2026-05-21",
  "depth": "standard",
  "purpose": "decision_support"
}
```

## Edge cases & failure modes

- **Vague question** — push back; sharpen before searching. Vague questions produce vague answers.
- **Contested topics with active political dimension** — present multiple positions; avoid taking sides unless evidence is overwhelming
- **Frontier topics** (very new) — flag that the literature is thin; rely on pre-prints + expert commentary with caveats
- **Pseudoscience adjacent** — don't false-balance with credible science; note when a "position" is fringe
- **Citation laundering chains** — claim A cites B cites C, and C doesn't actually say it; verify primary
- **Predatory journals** — flag and discount
- **AI-generated papers / blogs** — flooding the literature; identify and exclude
- **Paywalled key sources** — note inability to fully access; offer to consult abstracts; recommend interlibrary loan
- **Foreign-language literature** — explicitly note language coverage; offer to extend if material
- **Outdated foundational works** — distinguish foundational (durable) from empirical (refreshes)
- **Citation count as proxy for quality** — useful but biased toward older / famous; don't over-rely
- **Single-source claims** — flag explicitly; refuse to assert strongly
- **Conflict of interest** — note funding sources / author affiliations when relevant
- **Reproducibility concerns** — for empirical psychology / social sciences / nutrition / etc., apply extra skepticism to non-replicated findings
- **The "I want this to be true" trap** — when stance is requested, steelman fairly; do not cherry-pick
- **Quotes out of context** — paraphrase with cite is safer than partial quote

## Disclaimers (always include)

- AI-assisted research; verify any claim before using in a critical context
- Not professional advice (legal, medical, financial)
- Sources reflect the state of literature as of search date
- Confidence ratings are subjective; reasonable people may weight differently

## Related skills

- [[research-news]] — for time-scoped current events
- [[research-market]] — for commercial market sizing
- [[research-regulation]] — for regulatory-specific deep research
- [[research-company]] / [[research-person]] / [[research-competitor]] — for entity-specific research
- [[read-pdf]] / [[read-webpage]] — to ingest sources
- [[analyze-policy]] — when the topic is a regulation/standard
- [[write-report]] — for full report deliverable
- [[write-memo]] — for decision-oriented synthesis
- [[write-summary]] — for executive distillation
