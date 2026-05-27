---
name: regulation_researcher
description: Find and summarize applicable regulations for an activity, product, jurisdiction, or industry — locate primary text, capture amendments and effective dates, surface enforcement history and guidance, and identify cross-jurisdictional overlaps. Use when the user needs to know "what rules apply to X?" or "what regulations affect Y?". Hands off to [[analyze-policy]] for control mapping.
---

# research-regulation

Identify which regulations, standards, and guidance documents apply to a defined activity / product / company / jurisdiction. Locate and summarize primary text. Capture amendments, effective dates, enforcement actions, and regulator guidance. Cross-walk overlapping jurisdictions. Not legal advice.

## When to use

Invoke this skill when:
- A business launches into a new product, market, or jurisdiction and needs to know what applies
- A compliance team needs to scan for new or amended regulations
- A privacy / security review needs to confirm which frameworks govern a system
- A market-entry decision needs a regulatory landscape view
- An incident response needs to identify reporting obligations
- A legal / policy team needs background on regulator stance and enforcement trends

For deep clause-by-clause mapping of a specific regulation to internal controls, hand off to [[analyze-policy]]. For broad cross-disciplinary research use [[research-topic]].

## Inputs

- **subject** (required): what's being regulated — describe the activity, product, data type, sector, etc. ("Cross-border health-data analytics offered by a US company to EU hospitals")
- **jurisdictions** (required): countries / regions / states to consider
- **depth** (optional): `scan` (high-level inventory of what applies), `standard` (default — inventory + summaries), `deep` (full mapping + enforcement + guidance)
- **time_horizon** (optional): `current` (default), `pending` (include proposed / forthcoming rules), `historical` (include sunset/repealed)
- **angle** (optional): specific obligation type — privacy, security, financial, environmental, employment, AI, export control, sanctions
- **company_context** (optional): size, sector, public/private — drives applicability thresholds
- **as_of_date** (optional): default = today
- **output_format** (optional): `markdown` (default), `xlsx` (regulation register), `json`

## Extraction targets

### Regulation inventory
For each applicable regulation:
- **Short name + long title** (e.g. "GDPR — Regulation (EU) 2016/679")
- **Issuing authority** (legislature, regulator, agency)
- **Type** (statute, regulation, directive, executive order, guidance, standard, case law)
- **Jurisdiction** (territorial + extraterritorial reach)
- **Effective date** and any transition / phased dates
- **Most recent amendment** + amendment history (high level)
- **Status** (in force / pending / sunset / repealed / superseded)

### Applicability assessment
- Why this regulation applies (which thresholds / triggers / activities)
- Who's covered (controller / processor / provider / deployer / operator / supplier etc.)
- Any exemptions / carve-outs the subject may meet
- Materiality (core obligation vs. tangentially relevant)

### Core obligations (summary level — handoff to [[analyze-policy]] for full mapping)
- 3–7 most important obligations
- Notification / reporting timelines (e.g. 72h breach notification)
- Documentation requirements at a glance
- Penalty structure (fine ranges, criminal liability, license risk)
- Enforcement authority

### Guidance & interpretation
- Regulator-issued guidance (FAQs, opinions, technical specifications)
- Case law / enforcement decisions that have interpreted the regulation
- Industry-recognized interpretations (where official guidance lacking)
- Pending consultations / draft guidance

### Enforcement & precedent
- Notable enforcement actions in last 24 months
- Fine patterns (typical sizes, repeat themes, multi-jurisdictional actions)
- Regulator priorities (where they're focusing inspections)
- Class action / private-right-of-action exposure

### Cross-jurisdictional overlap
- Which regulations cover similar ground across jurisdictions
- Conflicts (where compliance with one would violate another)
- Mutual recognition / safe harbor / adequacy mechanisms
- Sequencing (which jurisdiction's compliance can be leveraged for others)

### Related standards & frameworks
- Voluntary standards relevant to compliance (ISO, NIST, SOC 2)
- Industry codes of conduct
- Certification schemes
- Self-regulatory bodies

### Forthcoming changes
- Proposed legislation
- Pending court cases that could shift interpretation
- Regulator-signaled enforcement priorities

## Source playbook

| Source | Use for |
|---|---|
| Official legislative portals (EUR-Lex, congress.gov, legislation.gov.uk, FedReg, regulations.gov) | Primary text |
| Regulator websites (ICO, CNIL, FTC, SEC, CFPB, HHS-OCR, FDA, etc.) | Guidance, enforcement decisions, FAQs |
| Court databases (CURIA, PACER, BAILII, state courts) | Case law |
| OECD / WTO / UN bodies | Cross-border instruments |
| Treaty databases | Mutual agreements (e.g. EU-US Data Privacy Framework) |
| Standards bodies (ISO, NIST, IEC, IEEE) | Voluntary/mandatory standards |
| Industry associations | Self-regulatory codes |
| Reputable law-firm alerts (Cleary, Hogan Lovells, Linklaters, Wilson Sonsini, etc.) | Recent developments, interpretation |
| Specialized trackers (IAPP for privacy, Compliance.ai, Westlaw Edge) | Aggregated horizon-scanning |
| Government Gazette / Official Journal | Amendments and entries into force |

Be skeptical of: AI summaries of regulations (often outdated or hallucinated), single-firm interpretations as definitive, news headlines without verifying primary text.

## Workflow

1. **Sharpen the question**
   - What activity / product / data / actor?
   - Which jurisdictions?
   - What obligation lenses (privacy, security, financial, etc.)?
   - Restate before searching

2. **Build a jurisdiction × topic matrix**
   - For each jurisdiction × topic, identify the likely primary regulations
   - Common groupings:
     - Privacy: GDPR (EU), CCPA/CPRA (CA), VCDPA (VA), LGPD (BR), POPIA (ZA), PIPL (CN), DPDP (IN), APP (AU), PIPEDA (CA)
     - Security: NIS2 (EU), DORA (EU FinServ), NYDFS Cyber (NY), HIPAA Security (US health), PCI-DSS (global card)
     - AI: EU AI Act, NIST AI RMF, state-level AI laws, sector overlays
     - Financial: SEC/CFTC rules, MiFID II, MAR, Reg BI, Basel III, AML/KYC stacks
     - Employment: state/federal labor codes, GDPR for employee data, AI hiring laws
     - Export / sanctions: EAR, ITAR, OFAC, EU dual-use, UK trade controls
     - Health/safety: FDA, EMA, CE Marking, MDR
     - Environmental: EPA, REACH, CBAM
     - Sector overlays where applicable

3. **Pull primary text for each**
   - Fetch official version (not summaries) from primary portal
   - Capture: version, effective date, latest amendment, URL, accessed date
   - Hand to [[read-pdf]] / [[read-webpage]] for ingestion

4. **Determine applicability**
   - For each regulation, walk the applicability conditions
   - Triggers: territorial nexus, target market, processing activities, headcount/revenue thresholds, data subject location, etc.
   - Conclude: applies / applies partially / does not apply
   - Show the reasoning, not just the conclusion

5. **Summarize core obligations**
   - 3–7 most important per regulation
   - Include timelines and penalties
   - Defer full mapping to [[analyze-policy]]

6. **Pull regulator guidance**
   - Most regulators publish FAQs, opinions, technical specs
   - These resolve ambiguity in primary text
   - Capture the most recent and most relevant

7. **Survey enforcement**
   - Last 24 months of enforcement actions in each jurisdiction
   - Surface patterns: who's being fined, how much, for what
   - Identify regulator priorities

8. **Cross-walk**
   - Where regulations overlap (e.g. GDPR + UK GDPR + CCPA + LGPD — all privacy)
   - Where they conflict (US discovery vs. EU data transfer; encryption mandates vs. lawful intercept)
   - Where compliance with one substantially covers another (adequacy, mutual recognition)

9. **Horizon scan (when time_horizon includes `pending`)**
   - Bills introduced
   - Draft regulations out for consultation
   - Pending court cases
   - Regulator-signaled priorities (speeches, annual reports)

10. **Produce the regulation register**
    - One-stop list of every applicable / relevant regulation
    - Sorted by jurisdiction and topic
    - Each entry: name, status, applicability, top obligations, penalties, recent enforcement, sources

## Output contract

```json
{
  "scope": {
    "subject": "Cross-border health-data analytics offered by a US company to EU hospitals",
    "jurisdictions": ["US (federal + relevant states)", "EU (block + DE, FR)", "UK"],
    "topics": ["privacy", "health data", "AI", "security"],
    "as_of": "2026-05-21"
  },
  "regulations": [
    {
      "id": "REG-001",
      "short_name": "GDPR",
      "long_title": "Regulation (EU) 2016/679",
      "issuing_authority": "European Parliament & Council",
      "type": "regulation",
      "jurisdiction": "EU + extraterritorial",
      "effective_date": "2018-05-25",
      "status": "in_force",
      "applicability": {
        "applies": true,
        "rationale": "Offering services to data subjects in the EU and monitoring their behavior; Art. 3(2)(a)(b)"
      },
      "core_obligations": [
        "Lawful basis for processing (Art. 6); special category basis for health data (Art. 9)",
        "DPIA for high-risk processing (Art. 35)",
        "Cross-border transfer mechanism (Chapter V)",
        "72h breach notification to supervisory authority (Art. 33)",
        "Data subject rights — access, deletion, portability (Chapter III)"
      ],
      "penalties": "Up to €20M or 4% global turnover, whichever higher",
      "recent_enforcement_themes": ["Cross-border transfer mechanism failures", "Consent quality in adtech", "Inadequate breach response"],
      "guidance_pointers": [
        {"source": "EDPB Guidelines 05/2022 on use of facial recognition...", "url": "..."}
      ],
      "primary_source": {"url": "https://eur-lex.europa.eu/...", "accessed": "2026-05-21"}
    },
    {
      "id": "REG-002",
      "short_name": "HIPAA",
      "..." : "..."
    }
  ],
  "cross_walks": [
    {
      "topic": "Cross-border health data transfer",
      "regulations_in_play": ["GDPR Ch. V", "HIPAA Privacy Rule", "EU-US Data Privacy Framework"],
      "interaction": "GDPR governs export from EU; DPF provides one valid transfer mechanism for participating US recipients; HIPAA's permitted-disclosures framework still applies on US receipt",
      "conflicts": []
    }
  ],
  "horizon_scan": [
    {"item": "EU Health Data Space Regulation (EHDS)", "status": "Adopted; phased application beginning 2027", "implication": "..."}
  ],
  "priority_actions": [
    "Confirm EU DPO designation requirement",
    "Validate DPF participation or SCC posture",
    "Run DPIA for cross-border analytics flows",
    "Update breach notification runbook for 72h EU requirement"
  ],
  "sources": [
    {"type": "primary", "url": "https://eur-lex.europa.eu/...", "accessed": "2026-05-21"}
  ],
  "limits": [
    "Member-state implementations not surveyed beyond DE/FR",
    "State-level US AI laws not fully scoped",
    "Hand-off to qualified counsel required for definitive applicability"
  ],
  "disclaimers": ["Not legal advice."]
}
```

## Edge cases & failure modes

- **Federated jurisdictions** (EU directives implemented by member states; US states; Indian states post-DPDP) — flag that primary EU text must be paired with national transposition
- **Extraterritorial scope** — GDPR, CCPA, AI Act, sanctions all reach beyond their home jurisdictions; assess on activity, not just entity location
- **Sector overlays** — banking + privacy, health + privacy, AI + sector specific — show stacking, don't pick one
- **Pending vs. in-force** — never present pending legislation as binding; flag clearly
- **Translation issues** — official translations exist but vary; for binding interpretation use the language version that's authoritative
- **Adequacy / safe harbor evolution** — these change (Schrems decisions, DPF status) — date-stamp aggressively
- **Sanctions / export-control overlap** — small change in entity ownership or end-use changes the regime; flag complexity
- **Industry self-regulation vs. binding law** — be clear which is which
- **Common-law jurisdictions** — much of compliance lives in case law, not statute; survey both
- **Regulatory consolidation** (regulations referencing other regulations) — chase the chain
- **Soft-law instruments** — guidance is not law but failure to follow may evidence violation; capture status clearly
- **Geopolitical sensitivity** — China PIPL/DSL/CSL, Russia data localization, India intermediary rules — these come with execution risk beyond legal text
- **AI hallucination risk on legal text** — always verify against primary; do not paraphrase regulations from memory
- **Bar admission constraints** — research is not legal advice; recommend qualified counsel for execution decisions

## Disclaimers (always include — prominently)

- **Not legal advice.** Engage qualified counsel licensed in each relevant jurisdiction
- Regulations evolve; refresh research for any decision that depends on current state
- Applicability is fact-dependent; thresholds, exemptions, and triggers require legal interpretation
- Enforcement priorities shift; recent patterns may not predict future actions

## Related skills

- [[analyze-policy]] — for deep clause-by-clause mapping to internal controls
- [[research-topic]] — for broader cross-disciplinary research
- [[research-news]] — for ongoing enforcement and regulatory monitoring
- [[read-pdf]] / [[read-webpage]] — to ingest legal text
- [[write-memo]] — to communicate regulatory implications to leadership
- [[write-report]] — for full regulatory landscape report
- [[write-presentation]] — for board / audit committee readouts
