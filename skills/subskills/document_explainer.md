---
name: document_explainer
description: Walk through a complex document section by section — contracts, technical specs, regulations, research papers, financial filings. Calls out what each section means, why it matters, how it connects, and what to watch for. Use to help someone navigate a document they need to understand but lack the context for.
---

# explain-document

Guide a reader through a complex document section by section, explaining what each part means, why it's structured the way it is, where the traps are, and how sections connect. Different from [[write-summary]] (compresses) and [[translate-jargon]] (changes register) — this skill teaches the document.

## When to use

Invoke this skill when:
- A user has been handed a contract / spec / regulation / research paper / 10-K and needs to understand it
- A new hire needs to navigate a key internal document (employee handbook, policy stack, technical architecture)
- A buyer needs to read a vendor's MSA before signing
- A non-specialist needs to read specialist content (a lawyer reading a research paper, an engineer reading a contract)
- A document has been redlined and the user needs to understand the changes ([[compare-documents]] complements)

## Inputs

- **document** (required): the document to walk through
- **reader_background** (required): the user's level / role / familiarity with the domain
- **purpose** (required): why they're reading — sign / review / decide / learn / negotiate
- **focus** (optional): areas of particular interest
- **time_budget** (optional): quick scan / careful read / line-by-line study
- **prior_questions** (optional): things they've already wondered about
- **output_format** (optional): `markdown` (default), `annotated_document`, `interactive_qa`

## Standard structure of walkthrough

For each major section:

```
SECTION: <section title / number>

What this section is about (1–2 sentences in plain language)

What it actually says (key provisions / claims in plain terms)

Why it's structured this way (context, history, what problem it solves)

What to watch for (red flags, common gotchas, decision points for the reader)

How it connects to other sections (cross-references, definitions, dependencies)

What this means for YOU specifically (action items / decisions for the reader)
```

## Workflow

1. **Profile the document** — type, length, structure
2. **Build a roadmap** — sections in reading order with one-line "what this is" for each
3. **Decide depth per section** — not all sections deserve equal attention
   - For contracts: heavy on liability/IP/term; light on definitions (covered when used)
   - For specs: heavy on contracts/APIs/error cases; light on background
   - For regs: heavy on obligations affecting reader; light on out-of-scope
   - For papers: heavy on findings/method/limitations; light on related work
4. **Walk through in order, OR top-priority-first** based on user need
5. **For each section, produce the structured walkthrough** above
6. **Connect the dots**
   - Cross-references ("this section is what triggers the obligation in Section 4")
   - Definitions ("'Affiliate' here is defined back in Section 1.3 — note the 50% threshold")
   - Dependencies ("you can't agree to Section 8 without understanding Section 12 first")
7. **Surface what the document is silent about**
   - For a contract: missing clauses (DPA reference, IP clarification)
   - For a regulation: ambiguities awaiting guidance
   - For a spec: undefined behavior
8. **Reader-specific takeaways**
   - "Given your situation as [X], the most important sections are A, B, C"
   - "These three clauses you need to push back on"
   - "These two items require legal/SME review you can't do alone"
9. **Glossary appendix** — terms that recur with brief definitions
10. **Next-step recommendations** — what to do after reading

## Document-type adaptations

**Contracts (e.g. SaaS MSA)**
- Anchor on parties → term → scope → fees → IP → liability → termination
- Always callout: liability cap, indemnity scope, auto-renew, governing law
- Surface defined-term traps
- Mark "non-negotiable" boilerplate vs. negotiable substantive clauses

**Regulations (e.g. GDPR, AI Act)**
- Map obligations to reader's role (controller / processor / provider / deployer)
- Surface effective dates and transitions
- Surface penalties
- Surface guidance hierarchy (regulation → directive → guidance → case law)

**Technical specs**
- Anchor on API surface, contracts, error model
- Surface invariants / required behavior
- Distinguish normative ("MUST", "SHALL") from non-normative
- Surface backward-compatibility concerns

**Research papers**
- Anchor on research question → method → result → limitations
- Surface effect size / statistical significance
- Surface sample / population
- Place in literature context

**Financial filings (10-K, 10-Q)**
- Anchor on business → risks → financial statements → MD&A
- Surface segment data, major customer dependencies
- Surface accounting policy changes
- Surface footnotes (where the interesting stuff hides)

**Policy documents**
- Anchor on scope / applicability → obligations → exceptions → enforcement
- Surface effective dates and exceptions
- Surface who decides on exceptions

## Output contract

```json
{
  "document": {"name": "Vendor MSA v2.1.docx", "type": "contract", "pages": 28, "complexity": "high"},
  "reader_profile": {"role": "Head of Engineering", "purpose": "Signing decision; not a lawyer"},
  "roadmap": [
    {"section": "1 Definitions", "what_it_is": "Glossary; matters because key obligations depend on these meanings"},
    {"section": "2 Services", "what_it_is": "What the vendor will provide"},
    {"section": "8 Limitation of Liability", "what_it_is": "How much the vendor will owe if something goes wrong"}
  ],
  "walkthrough": [
    {
      "section": "8 Limitation of Liability",
      "page": 14,
      "plain_summary": "Caps the vendor's financial responsibility to a defined amount — typically the most-negotiated clause in any MSA",
      "key_provisions": [
        "Total liability cap = 12 months of fees paid (Sec 8.2)",
        "Excludes 'indirect, consequential, lost profits' (Sec 8.3)",
        "Carve-outs (uncapped): indemnification, confidentiality breach, gross negligence (Sec 8.4)"
      ],
      "why_structured_this_way": "Vendors price assuming a finite liability ceiling; uncapped liability is rare. Customers typically push to widen carve-outs (data breach especially) and lift cap.",
      "what_to_watch_for": [
        "Cap of 12 months is on the low end for enterprise SaaS; you may want 24–36 months given your use case",
        "Data breach is NOT explicitly in the carve-outs — that's a gap many customers push to add",
        "'Excluding indirect damages' eliminates most consequential losses — be sure your direct damages would be enough to be made whole"
      ],
      "connects_to": [
        "Insurance requirements in Sec 11 — vendor's coverage should support the cap",
        "Indemnity scope in Sec 9 — the indemnity carve-out is what makes Sec 9 meaningful"
      ],
      "what_this_means_for_you": "Given you'll be giving this vendor access to customer PII, push for: (1) data breach as super-cap carve-out, (2) cap of 24 months minimum, (3) cyber insurance evidence in Sec 11. Legal can negotiate, but you'll need to flag the priority."
    }
  ],
  "what_document_is_silent_about": [
    "No DPA reference — you'll need a separate DPA for GDPR",
    "Sub-processor list not mentioned"
  ],
  "reader_specific_priorities": ["Sections 8, 9, 11, 12.5 (data)", "Definitions of 'Confidential Information' and 'Affiliate'"],
  "next_steps": [
    "Share Section 8 concerns with Legal",
    "Request DPA addendum from vendor",
    "Confirm with Security that the SLA in Sec 7 meets requirements"
  ],
  "glossary": [{"term": "Affiliate", "definition": "Section 1.3 — entity controlling or controlled by 50%+ ownership"}]
}
```

## Edge cases & failure modes

- **Document with multiple audiences** (contract for both technical and legal review) — tailor walkthrough by reader; offer both views
- **Reader is the wrong person** (engineer reading a contract for execution) — flag and recommend legal escalation; provide walkthrough for review-not-signing
- **Translated document** — note translation status; recommend native review for binding versions
- **Outdated document version** — flag and recommend current version
- **Document references external documents** (incorporated by reference) — flag what's missing
- **Inconsistencies within document** (Section 4 conflicts with Section 12) — surface explicitly
- **Boilerplate that hides material clauses** — boilerplate ≠ unimportant; pay attention to e.g. assignment, governing law
- **Cultural / jurisdictional translation issues** — what's standard in one jurisdiction may be unusual in another
- **Privileged content** — restrict distribution of walkthrough
- **Reader asks for advice the skill can't give** (e.g. "should I sign?") — escalate to SME; the walkthrough informs, doesn't decide

## Disclaimers

- Walkthrough is explanatory; not a substitute for SME review for legally / contractually binding decisions
- Reader-specific takeaways are based on stated context; actual recommendations require qualified review

## Related skills

- [[analyze-contract]] / [[analyze-policy]] / [[analyze-rfp]] — for structured analysis of specific document types
- [[explain-concept]] — when underlying concepts also need teaching
- [[translate-jargon]] — when terminology is the main barrier
- [[compare-documents]] — when comparing versions
- [[read-pdf]] / [[read-docx]] — to ingest source
- [[write-memo]] — to produce a brief from the walkthrough
