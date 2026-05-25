---
name: presentation_writer
description: Generate slide decks from notes, specs, reports, or transcripts. Produces structured, audience-tuned decks for executive readouts, sales pitches, training, all-hands, conference talks. Use when the user asks for a "deck", "slides", "presentation", or wants a doc converted into one. Outputs .pptx or Markdown (Marp / Reveal.js).
---

# write-presentation

Generate slide decks that communicate the right thing to the right audience without becoming a wall of bullets. Decks are a different medium from documents: one idea per slide, the speaker carries the narrative, the slide supports it.

## When to use

Invoke this skill when:
- The user asks for "slides", a "deck", a "presentation", or to "convert this to slides"
- The deliverable is intended for live delivery (in-person or video call) or async self-read
- A [[write-report]] / [[write-proposal]] / [[write-memo]] needs a deck companion

## Inputs

- **purpose** (required): inform, persuade, decide, sell, teach, celebrate
- **audience** (required): exec, board, customer, prospect, team, conference
- **deck_type** (optional): `exec_readout`, `board`, `sales_pitch`, `internal_update`, `training`, `keynote`, `all_hands`, `qbr`
- **inputs**: source doc(s), notes, transcript, data
- **length** (optional): slide count target (default = depends on type — see below)
- **mode** (optional): `live` (in-person presenter) vs `async` (self-reading) — affects density
- **template**: corporate template file if available
- **output_format** (optional): `pptx` (default), `marp`, `reveal_md`, `gslides_markdown`

## Length defaults by deck type

| Type | Target slides | Density |
|---|---|---|
| Exec readout | 5–10 | Low (executive scan) |
| Board | 10–20 | Medium |
| Sales pitch | 10–15 | Low (live delivery) |
| QBR | 15–25 | Medium |
| Internal update | 5–10 | Low |
| Training | 30–60 | Medium-High |
| Keynote | 30–50 | Very low (1 idea/slide) |
| All-hands | 15–25 | Low |

## Standard structures

**Exec readout (5–10 slides)**
1. Cover (title, audience, date, presenter)
2. Bottom line / recommendation
3. Context (1 slide)
4. Key findings (1–3 slides, one finding per slide)
5. Recommendation detail
6. Asks / next steps
7. Appendix

**Sales pitch (10–15 slides)**
1. Cover
2. The problem (in customer's words)
3. Why it matters now (the catalyst)
4. The new way (your category/POV)
5. How it works (1–3 slides)
6. Proof (customer logos, results)
7. Differentiation
8. Implementation / what changes for them
9. Pricing summary
10. Call to action

**QBR (15–25 slides)**
1. Cover + agenda
2. Headline metrics vs plan (1 slide)
3. Wins (1–2 slides)
4. Misses + root cause (1–2 slides)
5. Per-workstream deep dive
6. Risks & dependencies
7. Next quarter focus
8. Asks of the audience
9. Appendix

**Keynote / conference (30–50 slides)**
- Each slide = one idea (image + few words)
- Arc: hook → tension → resolution → call to action
- Live-only — never share the deck as a doc

## Workflow

1. **Clarify before building**
   - Who is in the room?
   - What do you want them to do/decide/feel after this?
   - How long is the slot? (Rule of thumb: live = 1 slide / minute; async readouts can be denser)
   - Will the deck be circulated as a doc after? (Yes → add speaker notes; No → keep slides sparse)

2. **Outline first**
   - One-line title per slide, in order
   - Each title is a *full sentence claim*, not a topic
     - GOOD: "Revenue grew 12% YoY, driven by Enterprise"
     - BAD: "Revenue performance"
   - Reading just the titles, top to bottom, should tell the whole story

3. **Apply the one-idea-per-slide rule**
   - If a slide has two ideas, it's two slides
   - If you can't say the slide's point in one sentence, redesign it

4. **Slide layouts (use sparingly, not all on one slide)**
   - Big number + caption
   - Quote + attribution
   - Chart + 1-sentence takeaway
   - 2x2 matrix
   - Before/after
   - Step-by-step (left-to-right or numbered)
   - Logo wall (sales only)
   - Q&A / discussion prompt

5. **Charts**
   - One takeaway per chart, written into the slide title
   - Axis labels with units; source line in 8pt at bottom
   - Highlight the insight (color, arrow, callout); de-emphasize the rest
   - Never paste a screenshot of an Excel chart — rebuild it

6. **Text discipline**
   - Bullets ≤6 words each, ≤5 per slide for live; up to 8 for async
   - No paragraphs on slides — that's a [[write-report]]
   - 24pt body minimum for in-person; 18pt for screen-only
   - Verbs over nouns; numbers with units

7. **Visuals**
   - Real photos > stock photos > clipart (never clipart)
   - One color for emphasis, neutrals for everything else
   - Consistent margins; align to a grid
   - White space is signal, not waste

8. **Speaker notes**
   - For each content slide, draft 30–90 seconds of notes
   - Notes should include: setup line, the point, transition to next slide
   - If the deck will be shared as PDF, also write a one-line "narrator caption" because the audience won't hear you

9. **Cover and closing**
   - Cover: title, subtitle (audience or topic), name, date — not too clever
   - Closing: clear ask or call to action; not "Thank you" as the final word

10. **Format & export**
    - Markdown → PPTX via `pandoc -f markdown -t pptx --reference-doc=template.pptx`
    - Or generate with `python-pptx` for fine control (charts, exact positioning)
    - Marp / Reveal.js for code-friendly Markdown decks
    - When a corporate template exists, use its master slides (do not duplicate layouts)

## Anti-patterns to avoid

- **Walls of bullets** — split into multiple slides or rethink
- **Title that doesn't say anything** ("Overview") — replace with a claim
- **Two charts on one slide with no takeaway** — pick the one that matters
- **Animations and transitions for their own sake** — distract from content
- **Tiny screenshots** — replace with a recreated chart or a zoomed crop with annotation
- **Read-aloud bullets** — if you'll read every word, the slide is wrong
- **Generic "Thank You / Questions?" closer** — close on the ask instead
- **Acronyms not defined** — define on first use in the speaker notes
- **No source citations** — every external number needs a source line

## Output contract

```json
{
  "title": "...",
  "audience": "...",
  "slides": [
    {
      "index": 1,
      "layout": "title",
      "title": "Q1 readout — recommend Vendor X",
      "subtitle": "Platform team · 2026-05-21",
      "body": [],
      "image": null,
      "notes": "Opening: thank the room. Slot is 20 min, leaving 10 for discussion. Bottom line up front..."
    },
    {
      "index": 2,
      "layout": "big_number",
      "title": "Revenue grew 12% YoY, driven by Enterprise",
      "big_number": "+12%",
      "caption": "vs +6% plan",
      "notes": "..."
    }
  ],
  "appendix_start": 9,
  "estimated_minutes": 15
}
```

## Edge cases & failure modes

- **Source doc is huge** — compress via [[write-summary]] first, then storyboard from the summary
- **User pastes bullet-heavy slides and wants them "fixed"** — propose splitting into more slides with claim titles
- **Translation needed** — translate body and notes; keep numbers/dates/names; surface idioms for review
- **Corporate template lockdown** — preserve every required slide; use master layouts; don't override fonts
- **Sensitive content** — apply classification footer (Confidential, Internal); add NDA reminder slide if external
- **Recording / sharing** — recommend turning off notes export when sending; or add narrator captions
- **Accessibility** — alt-text on every image; sufficient contrast (4.5:1+); avoid color-only encoding in charts

## Related skills

- [[write-summary]] — to compress source material first
- [[write-report]] / [[write-memo]] / [[write-proposal]] — the doc version that the deck accompanies
- [[read-pdf]] / [[read-docx]] / [[read-pptx]] — to ingest existing material
- [[read-image]] — alt-text for slide images
