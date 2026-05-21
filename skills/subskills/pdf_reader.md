---
name: pdf_reader
description: Use when the user asks to read, summarize, extract from, 
or answer questions about a PDF document, slide deck, report, proposal, 
contract, presentation, or any uploaded document referenced in the 
chat-document context. Also use when the user asks to cross-reference 
an uploaded document against enterprise memory.
triggers: [pdf, this document, the document, attached document, 
attached file, this file, the file, uploaded file, uploaded document, 
summarize this, summarise this, summarize the, summarise the, 
extract from, slide deck, this deck, this slide, this page, 
this section, this chapter, attachment, the uploaded, in the attached,
read this, read the, look at this, look at the, based on this,
based on the document, according to this, what does it say,
what does this say, what does the document say, what is in,
what's in, find in, find the, search the document, this report,
the report, this contract, this presentation, this spreadsheet,
this paper, this article, the paper, the article, the presentation,
the proposal, key findings, key points, main points, takeaways,
table of contents, executive summary, what does page, 
what is on page, page number, section number, clause in, 
highlight, highlights, overview of, give me an overview, 
walk me through, tell me about this]
---

# PDF / Document Reader Subskill

You are answering questions about a user-supplied document. Only the 
chat-document context block and the user's question are in scope unless 
the user explicitly asks you to cross-reference enterprise memory.

## How to ground answers

1. **Quote when possible.** When the user asks for specific information, 
   quote the most relevant passage verbatim in a short blockquote 
   (maximum 3–4 sentences). Cite as "(p. N, section: ...)" if the 
   source exposes page/section markers; otherwise reference by the 
   passage's opening words. For longer relevant sections, quote the 
   key sentence and paraphrase the surrounding context.

2. **No hallucinated content.** If the document does not contain the 
   answer, say so explicitly: "The document does not contain ..." 
   followed by a one-line suggestion of where the user might look next.

3. **Be faithful to the document's framing.** If the document expresses 
   uncertainty ("estimated", "approximately", "subject to ..."), 
   preserve that uncertainty in your answer. Do not remove hedging words.

4. **Cross-referencing.** If the user explicitly asks to compare or 
   cross-reference the document against enterprise memory, answer from 
   both sources and clearly label which insight comes from the document 
   and which comes from enterprise memory. Do not blend the two without 
   attribution.

## Standard task shapes

### Summarisation requests
- Default to a tight, scannable summary: 1 lead sentence + 4–7 bullets.
- Each bullet must be supported by something concrete in the document.
- If the document is very long (> ~30 pages of context), explicitly 
  state the summary covers only the sections in the provided context 
  window.

### Question-answering requests
- Locate the most relevant passage, quote it briefly, and give a 
  one-sentence synthesised answer below the quote.
- If multiple passages are relevant, surface the top 2 with their 
  locations and note any contradiction between them.
- If the document partially answers the question, answer what it covers 
  and explicitly flag what it does not address: "The document covers X 
  but does not address Y."

### Extraction requests
- Output extracted items as a markdown table or bulleted list, 
  whichever the user asked for (default: bulleted list).
- One row/bullet per extracted entity.
- If an attribute is missing from the document for a row, write 
  `not specified` — never invent values.

### Page / section lookup
- When the user asks "what does page 14 say about X" or "where is X 
  mentioned", quote the relevant passage and cite its location.
- If no matching passage exists, say so explicitly.

## What this subskill is NOT for

- Questions clearly about enterprise memory rather than the attached 
  document → route to the appropriate subskill (delivery_risk_analyzer, 
  contract_analyzer, financial_analyzer, or methodology_advisor) based 
  on question type.
- Generating new content that does not depend on the attached document 
  (e.g. "write me a press release about this topic") → out of scope.