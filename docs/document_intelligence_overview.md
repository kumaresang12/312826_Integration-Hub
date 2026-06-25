# How Our Document Intelligence Works — A Plain-English Overview

*Audience: management / non-technical stakeholders. No coding knowledge required.*

---

## The one-paragraph summary

When a document is uploaded, our system **reads it, understands what kind of
document it is, and decides the smartest way to store it** so we don't waste
money and so answers come back accurate. Later, when someone asks a question, the
system **figures out where the answer is most likely to live and routes the
question there automatically**. The whole behaviour is controlled by a single
on/off switch, so we can turn the "smart" mode on or fall back to the simple
mode at any time.

---

## The problem we're solving

Organisations have two very different kinds of documents:

1. **Tables and records** — spreadsheets, CSV exports, price lists, salary
   sheets, inventory. These are rows and columns of facts.
2. **Narrative / prose** — contracts, reports, policies, meeting notes, emails.
   These are full of *people, places, and the relationships between them*.

Treating both the same way is expensive and gives worse answers:

- Running heavy AI "understanding" over a **spreadsheet** burns money and
  produces junk (it tries to invent relationships between rows that don't exist).
- Storing a **contract** only as plain text means we lose the ability to answer
  "who reports to whom?" or "how is Company A connected to Company B?".

So we needed the system to **tell the two apart and handle each correctly** —
automatically, at scale, without a human sorting documents by hand.

---

## The three layers, in plain English

Think of it like a **smart mailroom**.

```
  Upload                Storage decision            Answering questions
 ─────────             ──────────────────          ─────────────────────
  A document    ─▶   "What kind of doc      ─▶   "Where does the answer
  arrives             is this, and how             live, and how do I
                      should we file it?"          best find it?"

  (Layer 1:           (Layer 2:                    (Layer 3:
   Classification)     Storage / "Cognify")         Search)
```

### Layer 1 — Classification ("What kind of document is this?")

The moment a document is uploaded, the system inspects it and asks two simple
questions, in order:

1. **Is it a table or is it prose?** (its *shape*)
2. If it's prose, **is it rich enough in people/relationships to be worth the
   deeper, more expensive analysis?** (its *value*)

It answers these using a **cheapest-first checklist** — it stops as soon as it's
confident, so it almost never pays for the expensive checks:

| Check | What it looks at | Cost |
|---|---|---|
| **File type** | Is the file obviously a spreadsheet/CSV/data export? | Free / instant |
| **Shape** | Does the content *look* like a table (rows, columns, delimiters)? | Very cheap |
| **Business rules (ontology)** | If we've given it a "template" of what relationships matter for this collection (e.g. an HR org chart), does the document actually express those relationships? | Cheap |
| **Language analysis** | Does the text mention lots of named people/organisations and describe how they relate? | Moderate |
| **AI judgement** | Only for the genuinely ambiguous leftovers, ask an AI model for a final verdict. | Used rarely |

The outcome is a simple label for each document:

- **"Vector" (store as searchable text)** — for tables and records.
- **"Vector + Graph" (store as searchable text *and* a relationship map)** — for
  rich prose.

Importantly, the system also **records *why* it made each decision**, and staff
can see that reasoning in the interface (hover over any document to see "routed
here because it's 82% table-shaped", etc.). Nothing is a black box.

### Layer 2 — Storage / "Cognify" ("File it the smart way")

Based on the label from Layer 1, the document is filed differently:

- **Tables → searchable text only.** Fast, cheap, and we deliberately do **not**
  build a relationship map for them (it would be noise). They remain fully
  searchable.
- **Rich prose → searchable text *plus* a relationship map (knowledge graph).**
  This is the more expensive step, but it's only spent where it pays off — on
  documents where connections between people/entities actually matter.

The business effect: **we only pay for the deep analysis on the documents that
benefit from it.** A folder of price lists costs almost nothing to ingest; a
folder of contracts gets the full treatment.

> A useful mental model: every document becomes searchable. The "relationship
> map" is an *extra* layer we add only on top of the documents that deserve it.

### Layer 3 — Search ("Send the question to the right place")

When someone asks a question, the answer might live in a spreadsheet, in a
contract, or across both. A naive system guesses based only on how the question
is *worded* — and that guess is often wrong (e.g. it sends a salary question to
the "relationship map", which has no salary data, and gets nothing back).

Our smarter mode, called **AUTO**, does what a knowledgeable employee would do:

1. **Look at what's actually in this collection.** All tables? All prose? A mix?
2. **For a mixed collection, take a quick peek** to find *which documents* the
   question is really about.
3. **Route the question to the right method:**
   - If the answer lives in **table data** → use the fast text/record search.
   - If it lives in **rich prose** → let the system's own router pick the best
     graph-or-text approach.

And there's a **safety net**: if the chosen method comes back empty or errors,
the system **automatically retries with a more robust method** before giving up.
The user just gets a good answer; the retry happens invisibly.

The interface even shows which path was taken (e.g. *"AUTO → record search"*), so
results are explainable.

---

## Two ways to decide: per-document vs per-dataset

The "what kind of document is this?" decision (Layer 1) can be made at two levels
of granularity. This is a **single configurable setting**, and the rest of the
system (storage and search) automatically adapts to whichever one is chosen.

Think of a company onboarding a big box of paperwork:

- **Per-document** is like a clerk **inspecting every single page** and filing
  each one individually.
- **Per-dataset** is like a clerk **inspecting a representative handful**,
  concluding "this whole box is mostly spreadsheets," and filing the entire box
  the same way.

### Option A — Per-document (the precise approach)

Every uploaded file is examined on its own and filed by its own merits. A single
collection can freely mix tables and prose, and at question time the system works
out, per question, which documents to use.

- **Best for:** mixed collections where files genuinely differ (some tables, some
  contracts), and accuracy on each individual file matters most.
- **Trade-off:** every file is analysed, so ingestion does the most work (and, for
  the documents that need it, spends the most on AI analysis).

### Option B — Per-dataset (the fast, economical approach)

Instead of examining every file, the system **takes a representative sample** of
the collection, has them "vote," and applies **one decision to the whole
collection**. If most of the sample looks like tables, the whole dataset is
treated as tables; if most looks like rich prose, the whole dataset gets the
relationship map.

- **How the sample works:** it scales with collection size (a small fraction,
  with sensible minimum and maximum limits), so a 10,000-document collection does
  **not** pay to analyse all 10,000 — just a representative slice.
- **The "vote":** a simple majority decides. The threshold is tunable — lean it
  toward the cheaper option, or toward the safer-for-recall option, as policy.
- **Best for:** large, **uniform** collections (e.g. "all the monthly sales
  spreadsheets" or "all the policy documents"), where files are alike and the goal
  is speed and cost control.
- **Trade-off:** because one decision covers everything, a few odd-one-out files
  are treated like the majority. That's the deliberate price of the speed/cost
  saving.

### Side-by-side

| | Per-document | Per-dataset |
|---|---|---|
| **What's examined** | Every file | A representative sample |
| **Decision** | One per file | One for the whole collection |
| **Ingestion cost** | Highest (scales with every file) | Low (scales with the sample) |
| **Handles mixed content** | Yes, file by file | Treats the collection as one kind |
| **Best fit** | Mixed collections, max precision | Large, uniform collections, speed/cost |
| **When the decision is made** | At upload | At build ("cognify") time, from the sample |

Both options feed the exact same storage and search layers, and both are fully
explainable (the system records what it decided and why). Switching between them
is a configuration change — no rework, no data migration.

---

## Why this matters to the business

| Benefit | What it means in practice |
|---|---|
| **Lower cost** | We stop paying for heavy AI analysis on spreadsheets and price lists. Spend goes only where it adds value. |
| **Better answers** | Questions are routed to where the answer actually lives, so fewer "I couldn't find it" results. |
| **Scales without manual sorting** | No one has to label documents by hand — the system classifies every upload automatically. |
| **Explainable** | Every storage and routing decision comes with a human-readable reason, visible in the UI. Important for trust and audit. |
| **Resilient** | If the "best" method fails, an automatic fallback still produces an answer. |
| **Controllable** | A single switch turns the whole capability on, or reverts to the simple, legacy behaviour. |

---

## Safety, control, and graceful degradation

- **One master switch.** The entire capability (smart classification, smart
  storage, smart search) is governed by a single setting. Turn it **on** for the
  intelligent behaviour, or **off** to fall back to a simple, predictable mode —
  instantly, with no code changes.
- **Fails safe, never silently wrong.** If any advanced component is unavailable,
  the system automatically steps down to a simpler method rather than breaking.
- **Nothing is hidden.** Both the storage decision and the search routing are
  recorded with plain-language reasons that staff can inspect.

---

## A quick analogy to tie it together

Imagine a **world-class librarian**:

- When a new book arrives, they **glance at it** and instantly know whether it's
  a reference table (file it on the quick-lookup shelf) or a story full of
  characters and plot (file it *and* sketch a map of who's who). — *Classification + Storage*
- When you ask a question, they don't blindly run to one shelf. They **think
  about where the answer probably is**, go straight there, and if it's not there,
  **check the next most likely place** before telling you. — *Search*

That's exactly what this system does — automatically, for every document and
every question, at scale.

---

## Mini-glossary (for the curious)

| Term | Plain meaning |
|---|---|
| **Classification** | Automatically deciding what kind of document something is. |
| **Vector / "searchable text"** | Storing a document so it can be found by meaning, not just keywords. |
| **Knowledge graph / "relationship map"** | A map of people, things, and how they're connected, extracted from prose. |
| **Cognify** | Our name for the "file it the smart way" storage step. |
| **AUTO search** | The mode that automatically routes each question to the best place. |
| **Ontology / "template"** | A description of which relationships matter for a given collection (e.g. an org chart for HR docs). |
| **Fallback** | A backup method used automatically when the first choice doesn't work. |

---

*For the technical deep-dive (configuration, components, edge cases) see
`docs/document_routing_store_types.md`.*
