---
name: report_writer
description: Produce long-form business reports in standard formats — quarterly business reviews, market analyses, post-mortems, audit reports, white papers, annual reports. Use when the user wants a multi-section document with executive summary, structured findings, supporting evidence, and recommendations. Outputs Markdown, DOCX, or PDF.
---

# write-report

Generate long-form (10–60 page) business reports with consistent structure, defensible evidence trail, and a tone matched to the audience. Reports are heavier than memos and more analytical than proposals — they synthesize findings into recommendations and are expected to be archived and re-read.

## When to use

Invoke this skill when:
- The user asks for a "report", "QBR", "post-mortem", "audit", "market analysis", "white paper", or "annual report"
- The deliverable needs to span >5 pages with sections, figures, and an evidence appendix
- The work synthesizes inputs from multiple sources (data, interviews, prior docs)
- Output will be reviewed by stakeholders who weren't in the room

For shorter pieces use [[write-memo]] (1–3 pages) or [[write-summary]] (TL;DR-style).

## Inputs

- **purpose** (required): the question the report answers ("How did we perform in Q1?", "Should we enter market X?", "What caused the Apr 14 outage?")
- **audience** (required): executive / board / regulator / customer / internal team
- **report_type** (optional): `qbr`, `post_mortem`, `market_analysis`, `audit`, `white_paper`, `annual`, `custom`
- **length_target** (optional): page count or word range (default = 10–20 pages)
- **inputs**: source files / data tables / interview notes / prior reports — accepts handoffs from any `read-*` skill
- **tone** (optional): `formal` (default), `analytical`, `narrative`, `regulatory`
- **output_format** (optional): `markdown` (default), `docx`, `pdf`, `html`

## Standard structure

Anchor on this skeleton; adapt section names to report type:

1. **Cover page** — title, subtitle, author, date, version, classification
2. **Executive summary** (1 page) — what, so what, now what; the 5 numbers/facts a busy reader needs
3. **Table of contents** (auto-generated)
4. **Context & objectives** — why this report exists; what question(s) it answers; scope and out-of-scope
5. **Methodology** — data sources, time period, analytic approach, assumptions, caveats
6. **Findings** — the analytical core, broken into 3–7 themes; each finding stated as a claim followed by evidence
7. **Analysis / discussion** — interpretation, root causes, alternative explanations considered
8. **Recommendations** — prioritized, with owner, effort, expected impact, risk
9. **Risks & limitations** — what could be wrong; data gaps; confidence levels
10. **Conclusion** — restate the bottom line in plain language
11. **Appendix** — raw tables, methodology details, glossary, references
12. **References / sources** — every claim should trace to a source

Report-type variants:
- **QBR**: replace Methodology with "Period under review"; lead findings with metrics vs targets
- **Post-mortem**: add Timeline, Impact, Root cause(s), Contributing factors, Action items (blameless)
- **Audit**: add Control framework, Findings rated (High/Med/Low), Management response per finding
- **Market analysis**: add Market sizing (TAM/SAM/SOM), Competitive landscape, Customer segments
- **White paper**: add Problem statement, Solution thesis, Case study/evidence, Call to action
- **Annual**: add Year in review, Financial highlights, Forward-looking statements, Governance

## Workflow

1. **Clarify before writing**
   - If purpose or audience is vague, ask up to 3 sharp questions
   - Confirm length, deadline, distribution list, classification (Public / Internal / Confidential)

2. **Inventory inputs**
   - List every source the report will rely on
   - For missing data, surface the gap up front — don't fabricate to fill space

3. **Build an outline first**
   - Draft section headings + one-sentence intent per section
   - Share with the user for sign-off before writing prose (saves rework)
   - Each finding should appear in the outline as a claim, not a topic

4. **Write findings claim-first**
   - Lead each finding with the claim ("Revenue grew 12% YoY, driven by Enterprise"), then evidence (table/chart), then "So what"
   - Every number traces to a footnote or appendix table
   - Use the BLUF (Bottom Line Up Front) discipline for each section

5. **Draft the executive summary last**
   - Pull the 5–7 most important sentences from the body
   - Test: a reader who only reads page 1 should be able to act on it

6. **Add figures and tables**
   - Number consistently (Figure 1, Table 1)
   - Each has a title, units, source line, and a one-sentence caption explaining what to notice
   - Don't include a figure that doesn't change the reader's mind

7. **Tone calibration**
   - Match the audience: board = strategic + concise; regulator = literal + cautious; team = pragmatic + specific
   - Active voice; past tense for events, present tense for current state, conditional for forecasts
   - Avoid: "leverage", "synergy", "robust", "best-in-class", and other empty intensifiers

8. **Review pass**
   - Every recommendation has an owner and a measurable success criterion
   - Every claim has a source
   - Numbers reconcile across sections (the headline figure on page 1 must match the table on page 14)
   - Acronyms defined on first use; glossary in appendix
   - Forward-looking statements flagged as such

9. **Format & export**
   - Markdown → DOCX via `pandoc -f markdown -t docx --reference-doc template.docx`
   - Markdown → PDF via `pandoc -t pdf --pdf-engine=xelatex` or LibreOffice headless
   - Apply corporate template if user provides one

## Output contract

```json
{
  "title": "...",
  "version": "1.0",
  "classification": "Internal",
  "executive_summary": "...",
  "sections": [
    {"heading": "Methodology", "level": 1, "body_markdown": "..."},
    {"heading": "Findings", "level": 1, "subsections": [
      {"heading": "Revenue", "claim": "...", "evidence": [...], "so_what": "..."}
    ]}
  ],
  "recommendations": [
    {"id": 1, "text": "...", "owner": "...", "effort": "M", "impact": "H", "risk": "L", "by_date": "2026-09-01"}
  ],
  "figures": [{"id": "Figure 1", "title": "...", "caption": "...", "source": "..."}],
  "references": [{"id": 1, "citation": "..."}],
  "appendix": ["..."]
}
```

## Edge cases & failure modes

- **Insufficient data** — write the report with gaps explicitly noted; don't invent numbers
- **Conflicting sources** — present both, explain which is preferred and why
- **Sensitive findings** (security, HR, regulatory) — apply correct classification; route through legal/comms review reminder
- **Forecasts & projections** — always label as such; show assumptions; state confidence interval
- **Very long inputs (1000+ pages of source material)** — pre-summarize via [[write-summary]] and cite the summary
- **Multi-language audience** — write in primary language; offer a translated executive summary
- **Template lock-in** — if a corporate template is mandatory, preserve every required placeholder

## Related skills

- [[write-memo]] — when the user really wants 1–2 pages, not 20
- [[write-summary]] — to compress source material before drafting
- [[write-presentation]] — to convert the report into a deck for readouts
- [[read-pdf]] / [[read-docx]] / [[read-xlsx]] — to ingest source material
