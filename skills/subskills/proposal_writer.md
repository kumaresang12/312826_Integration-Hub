---
name: proposal_writer
description: Client proposals, Statements of Work (SOWs), RFP responses, and project proposals. Use when the user needs to pitch a scope of work to a client or stakeholder — including problem statement, approach, deliverables, timeline, pricing, terms, and acceptance criteria. Outputs Markdown, DOCX, or PDF with a defensible structure.
---

# write-proposal

Draft client-facing proposals and SOWs that win business and survive procurement. A proposal is a sales document AND a contract precursor: it must persuade the buyer and be safe to sign. Different from [[write-report]] (analytical) and [[write-memo]] (internal decision).

## When to use

Invoke this skill when:
- The user is responding to an RFP/RFQ/RFI
- The user is writing a Statement of Work (SOW) for a known client
- The deliverable needs scope, deliverables, timeline, pricing, and acceptance criteria
- A consulting / services / agency engagement needs to be documented before kickoff
- Capital projects need a project proposal for approval

## Inputs

- **client** (required): organization + key stakeholders + decision maker
- **problem** (required): the client problem this proposal solves (in the client's words if possible)
- **proposal_type** (optional): `rfp_response`, `sow`, `project_proposal`, `consulting_engagement`, `services`, `grant`
- **scope_inputs**: discovery notes, prior conversations, RFP text, existing data
- **constraints**: budget caps, timeline, mandatory terms, exclusions
- **pricing_model**: `fixed_fee`, `time_and_materials`, `milestone`, `subscription`, `hybrid`
- **length_target** (optional): default = 8–20 pages
- **output_format** (optional): `markdown` (default), `docx`, `pdf`

## Standard structure

1. **Cover page** — title, client name, your org, date, proposal ID, version, contact, validity period
2. **Cover letter / Executive summary** (1 page)
   - Restate the client's problem in their words
   - Your proposed approach in one paragraph
   - Why your firm (1–3 sentences)
   - Investment summary (price + timeline at the top, not buried)
3. **Understanding of requirements** — prove you read the brief / RFP
   - Restate goals, success criteria, constraints
   - Surface anything ambiguous as an "assumption"
4. **Proposed approach / methodology**
   - High-level approach (one paragraph + diagram)
   - Phases / workstreams with objectives per phase
   - Roles & responsibilities (yours + client's)
5. **Scope of work** — the contractual heart
   - **In scope**: enumerated deliverables, each with a clear definition of done
   - **Out of scope**: explicit list — protects both sides
   - **Assumptions**: what must be true (access, data quality, decisions by date)
   - **Dependencies**: what the client must provide and by when
6. **Deliverables**
   - Each: name, format, owner, due date, acceptance criteria
   - Distinguish "draft" vs "final" deliverables
7. **Timeline & milestones**
   - Gantt or table view
   - Key client decision points marked
   - Critical path called out
8. **Team & qualifications**
   - Named team with allocations (%, hours/wk)
   - Relevant case studies (2–3, tied to this client's problem)
   - Bios for senior team members
9. **Pricing & commercial terms**
   - Total investment + breakdown (by phase or workstream)
   - Pricing model and assumptions (e.g. for T&M: rate card + estimate)
   - Payment schedule
   - What triggers change orders
   - Travel & expenses policy
   - Currency, taxes, validity period
10. **Risks & mitigations** — 3–5 most material, with mitigations
11. **Governance**
    - Cadence (weekly status, monthly steering)
    - Escalation path
    - Decision rights
    - Change control process
12. **Terms & conditions** (or pointer to MSA)
    - IP ownership
    - Confidentiality
    - Warranties / limitations of liability
    - Termination
    - Acceptance process
13. **Signatures** — names, titles, date, e-sig blocks
14. **Appendices** — detailed methodology, team bios, case studies, references, security & compliance

Variants:
- **RFP response**: add a compliance matrix mapping every RFP requirement → response section; do not skip any "must" requirement
- **SOW (under MSA)**: shorter — assumes T&Cs live in the master agreement; lead with scope, deliverables, price
- **Grant**: replace pricing with budget detail + match funding; add evaluation plan
- **Project proposal (internal)**: replace commercial terms with cost-benefit + ROI

## Workflow

1. **Read the brief carefully**
   - If RFP: extract every "must", "should", "may"; build a compliance matrix before writing prose
   - Note evaluation criteria and weighting
   - Capture mandatory format requirements (page limits, font, sections)

2. **Confirm the win theme**
   - Why should the client pick you, in one sentence? Repeat this theme in cover letter, approach, team, and pricing rationale

3. **Scope rigorously**
   - In-scope list = what you commit to deliver
   - Out-of-scope list = the boundary; usually more important than in-scope
   - Assumptions = the conditions under which your estimate holds
   - Dependencies = what the client must do for you to deliver

4. **Estimate honestly**
   - Bottom-up by deliverable; cross-check top-down by comparable engagement
   - Add a contingency line (typically 10–20%) labeled honestly, not hidden
   - For fixed-fee: state the assumptions; spell out change-order triggers

5. **Pricing transparency**
   - Show breakdown not just totals
   - State currency and taxes explicitly
   - State validity period — typically 30/60/90 days

6. **Acceptance criteria for every deliverable**
   - Avoid "client satisfaction" as an acceptance criterion — too subjective
   - Use measurable / demonstrable criteria ("passes the listed test cases", "reviewed and signed off within 5 business days")

7. **Risk register**
   - Top 3–5; each with likelihood, impact, mitigation, owner
   - Includes risks to client's outcome AND to your delivery

8. **Legal scan**
   - Flag anywhere you're committing to liability, IP transfer, exclusivity
   - Recommend legal review before send
   - Never invent warranties

9. **Compliance check (RFP)**
   - Walk the compliance matrix one final time — every requirement addressed?
   - Page count under limit? Format requirements met? Required attestations included?

10. **Polish**
    - Client name spelled correctly throughout (test: search for old client names from your template)
    - All dates / amounts / names consistent across sections
    - Cover letter signed by the right level
    - Version number + date on every page

## Pricing tables (examples)

**Fixed fee, phased**
| Phase | Deliverables | Duration | Fee |
|---|---|---|---|
| Discovery | Current-state assessment, target architecture | 4 wks | $120K |
| Build | Production system + 3 integrations | 12 wks | $480K |
| Stabilize | Hypercare + handover | 4 wks | $80K |
| **Total** | | **20 wks** | **$680K** |

**Time & materials**
| Role | Rate (USD/hr) | Estimated hours | Estimated cost |
|---|---|---|---|
| Engagement lead | $350 | 80 | $28,000 |
| Senior engineer | $250 | 480 | $120,000 |
| Engineer | $180 | 320 | $57,600 |
| **Estimated total** | | **880** | **$205,600** |

## Output contract

```json
{
  "client": "...",
  "proposal_id": "...",
  "version": "1.0",
  "validity_days": 60,
  "executive_summary": "...",
  "scope": {"in": [], "out": [], "assumptions": [], "dependencies": []},
  "deliverables": [{"name": "...", "due": "...", "acceptance": "..."}],
  "timeline": [{"milestone": "...", "date": "..."}],
  "team": [{"name": "...", "role": "...", "allocation": "50%"}],
  "pricing": {"model": "fixed_fee", "total": 680000, "currency": "USD", "breakdown": []},
  "payment_schedule": [{"milestone": "...", "amount": 120000}],
  "risks": [{"risk": "...", "likelihood": "M", "impact": "H", "mitigation": "..."}],
  "terms": {"ip": "...", "confidentiality": "...", "termination": "..."},
  "signatures": [{"party": "Client", "name": "...", "title": "..."}]
}
```

## Edge cases & failure modes

- **No budget signal from client** — propose a range with what each tier delivers; do not anchor low
- **Aggressive RFP T&Cs** (uncapped liability, IP transfer of pre-existing IP) — flag and propose redlines; never accept silently
- **Multi-vendor RFP** — emphasize what only your firm can do; show realistic team availability
- **Government RFP** — comply strictly with format; include all attestations; certifications referenced by number
- **Existing MSA in place** — keep the SOW short; reference MSA clauses by number rather than restating
- **Discovery insufficient** — propose a paid discovery phase first, with a go/no-go for the larger engagement
- **Scope creep risk** — define change-order process up-front with rate, lead-time, and approval authority
- **Indemnity & liability caps** — recommend legal review; use standard caps (12 months fees) as a default starting position
- **Localization** — currency, holidays, working week (Sun–Thu in some regions), data residency, tax handling

## Related skills

- [[write-report]] — for the discovery report that justifies the proposal
- [[write-memo]] — for an internal go/no-go memo before submitting
- [[write-presentation]] — for the pitch deck that walks the buyer through the proposal
- [[write-email]] — cover note when sending the proposal
- [[read-pdf]] / [[read-docx]] — to ingest the RFP
