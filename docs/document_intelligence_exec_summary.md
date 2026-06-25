# Document Intelligence — Executive Summary & Slide Pack

*Companion to `docs/document_intelligence_overview.md`. Two formats below: a
one-page summary, then a slide-ready bullet version.*

---

## Part 1 — One-Page Executive Summary

### The bottom line
Our system **automatically understands each document, stores it the smart way,
and routes every question to where the answer actually lives** — cutting cost,
improving answer quality, and requiring zero manual sorting.

### The problem
We handle two very different document types: **tables/records** (spreadsheets,
price lists, salary sheets) and **narrative prose** (contracts, reports,
policies). Treating them the same is wasteful and inaccurate — heavy AI analysis
on a spreadsheet burns money for junk, while storing a contract as plain text
loses the "who-relates-to-whom" insight.

### What we built — three automatic layers
1. **Classify (on upload).** The system inspects each document and decides its
   type using a *cheapest-first* checklist that stops as soon as it's confident —
   so we rarely pay for the expensive checks.
2. **Store the smart way.** Tables are stored as fast, searchable text. Rich
   prose additionally gets a **relationship map** (knowledge graph). We only pay
   for deep analysis where it adds value.
3. **Search intelligently.** When a question arrives, the system checks what's
   actually stored, finds which documents are relevant, and routes the question
   to the best method — with an automatic retry if the first attempt comes up
   empty.

### Two ways to decide (configurable)
- **Per-document** — examine every file and file each on its own merits. Best for
  mixed collections where precision per file matters most.
- **Per-dataset** — examine a representative **sample**, let it vote, and apply one
  decision to the whole collection. Best for large, uniform collections; scales
  cost with the sample, not the full set (a 10,000-doc collection analyses only a
  slice). A single setting switches between them; storage and search adapt
  automatically.

### Why it matters
- **Lower cost** — deep AI analysis runs only where it pays off.
- **Better answers** — questions go where the answer lives; fewer dead ends.
- **Scales hands-free** — every upload is classified automatically.
- **Explainable** — every storage and routing decision carries a plain-language
  reason, visible in the interface (important for trust and audit).
- **Resilient & controllable** — automatic fallbacks prevent failures, and a
  **single master switch** turns the whole capability on or reverts to simple
  legacy behaviour instantly.

### In one analogy
A **world-class librarian**: glances at each new book to shelve it correctly, and
when asked a question, goes straight to the most likely shelf — checking the next
one if needed — instead of guessing blindly.

---

## Part 2 — Slide-Ready Bullets

> Copy/paste into slides. Each `##` is one slide; bullets are concise talking
> points.

---

### Slide 1 — Title
**Document Intelligence: Smarter Storage, Smarter Answers**
- Automatically understands, stores, and retrieves enterprise documents
- Cuts cost · improves accuracy · zero manual sorting

---

### Slide 2 — The Problem
- Two document types, very different needs:
  - **Tables/records** — spreadsheets, price lists, salary sheets
  - **Narrative prose** — contracts, reports, policies
- Treating them the same is **expensive and inaccurate**
  - Heavy AI on a spreadsheet → wasted spend, junk output
  - Contract as plain text → lose the "who-relates-to-whom" insight

---

### Slide 3 — Our Solution: Three Automatic Layers
- **1. Classify** — identify each document's type on upload
- **2. Store smart** — tables = searchable text; rich prose = text **+
  relationship map**
- **3. Search smart** — route every question to where the answer actually lives
- All automatic, at scale, no human sorting

---

### Slide 4 — Layer 1: Classification
- Asks two questions: *Is it a table or prose?* then *Is the prose worth deep
  analysis?*
- **Cheapest-first checklist** — stops as soon as it's confident
  - File type → shape → business rules → language analysis → AI (rarely)
- Records **why** each decision was made (visible in the UI)

---

### Slide 5 — Layer 2: Smart Storage
- **Tables → searchable text only** (fast, cheap, no noise)
- **Rich prose → text + relationship map** (where connections matter)
- Net effect: **pay for deep analysis only where it pays off**

---

### Slide 5b — Two Ways to Decide (configurable)
- **Per-document** — inspect every file, file each individually
  - Best for **mixed** collections; maximum precision per file
- **Per-dataset** — inspect a **representative sample**, vote, apply one decision
  to the whole collection
  - Best for **large, uniform** collections; cost scales with the sample, not the
    full set (10,000 docs → analyse only a slice)
- One setting switches modes; storage + search adapt automatically

---

### Slide 6 — Layer 3: Smart Search (AUTO)
- Checks **what's actually stored**, not just how the question is worded
- Peeks to find **which documents** the question is about
- Routes to the best method; **auto-retries** if the first attempt is empty
- Shows the chosen path in the UI (e.g. *"AUTO → record search"*)

---

### Slide 7 — Business Benefits
- **Lower cost** — analysis only where valuable
- **Better answers** — fewer "not found" results
- **Scales hands-free** — automatic classification
- **Explainable** — plain-language reasons for every decision
- **Resilient** — automatic fallbacks
- **Controllable** — single on/off master switch

---

### Slide 8 — Safety & Control
- **One master switch**: full intelligence ON, or simple legacy mode — instantly
- **Fails safe**: steps down to a simpler method instead of breaking
- **Transparent**: storage + routing decisions are recorded and inspectable

---

### Slide 9 — The Analogy
- Think of a **world-class librarian**:
  - Glances at each book → shelves it correctly *(classify + store)*
  - On a question → goes to the most likely shelf, checks the next if needed
    *(search)*
- That's this system — automatically, for every document and question

---

### Slide 10 — Summary
- Understands documents → stores them smartly → answers questions accurately
- **Lower cost, better quality, fully automatic, fully controllable**
