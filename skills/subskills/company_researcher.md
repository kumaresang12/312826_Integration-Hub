---
name: company_researcher
description: Build a structured company profile from public sources — overview, business model, financials, leadership, products, customers, competitors, recent news, hiring signals, technology stack, and risks. Use when the user names a company and wants a defensible briefing for sales, M&A diligence, partnership evaluation, investment screening, or competitive intelligence.
---

# research-company

Produce a structured, cited company profile from public sources. Outputs a briefing that a salesperson, investor, partner, BD lead, or analyst can act on. Every non-trivial claim must trace to a source.

## When to use

Invoke this skill when:
- A sales rep needs an account brief before a customer meeting
- An investor needs a screening profile before a first call
- An M&A team needs a quick-look diligence on a target
- A partnership team needs to vet a prospective partner
- Competitive intel needs a structured teardown (use [[research-competitor]] for the head-to-head version)
- A journalist / researcher needs background on an organization

## Inputs

- **company_name** (required): full legal name or commonly known name; disambiguate if multiple matches
- **identifiers** (optional): website, LinkedIn URL, ticker, registration number, country
- **depth** (optional): `brief` (≤1 page), `standard` (default, 2–4 pages), `deep` (5–10 pages with appendix)
- **purpose** (optional): `sales`, `investment`, `m_and_a`, `partnership`, `competitive_intel`, `journalism` — adjusts emphasis
- **angle** (optional): specific lens — e.g. "their security posture", "their EU operations", "their CFO transition"
- **as_of_date** (optional): default = today; affects recency cutoff
- **languages** (optional): include non-English sources if the company has material non-English presence
- **output_format** (optional): `markdown` (default), `docx`, `json`, `slide_outline`

## Extraction targets

### Identity
- Legal name(s), DBA names, prior names
- HQ + key offices, country of incorporation
- Founded year, founders
- Ownership: public (ticker + exchange) / private (lead investors) / subsidiary (parent) / nonprofit / government
- Website, primary domains
- Tax / company registration number(s)

### Business
- One-line description
- Business model (subscription, transactional, marketplace, hardware, services, ad-supported)
- Revenue streams
- Pricing (where disclosed)
- Sectors / verticals served
- Target customer segments (SMB / mid-market / enterprise / consumer)
- Geographic presence

### Scale
- Employees (with source, e.g. LinkedIn count, last filing, press release)
- Revenue (if disclosed — public filings, press releases, Crunchbase, PitchBook)
- Funding raised (rounds, lead investors, valuations)
- Growth signals (headcount trend, hiring velocity, recent expansion announcements)

### Products & services
- Major products and their positioning
- Recent launches
- Stated roadmap / public signals about direction

### Customers
- Named logos (from website, case studies, press releases)
- Customer concentration risk if disclosed (10-K item)
- NPS / customer reviews from G2/Capterra/TrustRadius (where applicable)

### Leadership & org
- CEO + key executives (last 3 years of changes)
- Board members
- Recent senior hires / departures
- Reporting structure (where disclosed)

### Financials
- For public: latest 10-K/10-Q highlights — revenue, growth, profitability, cash, debt
- For private: estimated revenue range, last valuation, runway signals
- Burn / profitability signals (recent layoffs, hiring freezes, expansion)
- Defer detailed financial analysis to [[analyze-financials]]

### Technology
- Public tech stack signals (job postings, engineering blog, BuiltWith, StackShare)
- Open source contributions, GitHub orgs
- Patents (USPTO, EPO, WIPO)
- Security & compliance certifications (SOC 2, ISO, HIPAA, FedRAMP) — from trust portals

### Partnerships
- Strategic partners
- Integrations
- Channel relationships
- Marketplace presence (AWS / Azure / GCP / Salesforce AppExchange / etc.)

### Recent news (last 12 months)
- Funding events
- M&A (acquired, acquired by, acquired others)
- Leadership changes
- Product launches
- Material press / regulatory / litigation events

### Risks & flags
- Active litigation, regulatory actions, enforcement
- Material press concerns
- Glassdoor / Reddit / community sentiment if relevant
- Sanctions, ownership concerns, geopolitical exposure

### Competitive context
- Named competitors (per their filings, analyst reports, customer comparisons)
- Defer head-to-head to [[research-competitor]]

## Source playbook

Prioritize primary sources; corroborate before stating as fact.

| Source | Use for |
|---|---|
| Company website + newsroom | Official statements, leadership, product, customers |
| SEC EDGAR (10-K/10-Q/8-K/proxy/S-1) | Public co financials, risks, executive comp, ownership |
| Companies House (UK), regional registries | Private co structure, directors, filings |
| Crunchbase, PitchBook, CB Insights | Funding history, investors |
| LinkedIn | Headcount trend, hiring velocity, key people, recent moves |
| Glassdoor, Indeed reviews | Culture signals (treat as anecdotal) |
| Press wires (Business Wire, PR Newswire) | Official announcements |
| Tier-1 press (FT, WSJ, NYT, Bloomberg, Reuters, sector-specific) | Independent reporting |
| Patent offices (USPTO, EPO, WIPO) | IP signals |
| Court records (PACER, CourtListener, local) | Litigation |
| Regulatory filings (FCC, FDA, EU registers) | Sector-specific |
| Trust portals (security.{co}, trust.{co}) | Compliance certs |
| Engineering blog, GitHub orgs | Tech stack, hiring signals |
| BuiltWith, Wappalyzer, StackShare | Inferred web stack (low confidence) |
| App stores (iOS, Android, Chrome) | Product portfolio, ratings, update cadence |
| OFAC, EU sanctions, UK FCDO | Sanctions screening |

## Workflow

1. **Disambiguate first**
   - Two "Acme Corp"s exist — confirm which one (industry, country, website)
   - Capture canonical identifiers (website, LinkedIn URL, ticker, registration number) for traceability

2. **Plan the search**
   - Map purpose → which sections matter most
     - Sales: customers, recent news, leadership, tech stack
     - Investment: financials, growth, ownership, risks
     - M&A: financials, IP, litigation, leadership stability
     - Partnership: integrations, customer overlap, financial stability
     - Competitive: products, pricing, customers, hiring
   - Identify must-have vs nice-to-have sections; respect depth budget

3. **Fetch primary sources**
   - Official site + newsroom + investor relations
   - For public: most recent 10-K + last 4 quarterly filings + recent 8-Ks
   - For private: registry filings + Crunchbase + LinkedIn
   - Hand off documents to [[read-pdf]] / [[read-webpage]]

4. **Corroborate**
   - Every numeric claim (employees, revenue, valuation): two sources OR a primary source explicitly cited
   - Distinguish "as reported by the company" from "independently verified"
   - When sources disagree, present both with citations and confidence

5. **Recency check**
   - Anchor every fact to a date — leadership changes weekly; ARR changes quarterly
   - Flag sources older than 12 months unless they're durable (founding date) — old data is more dangerous than no data

6. **Build the profile**
   - Executive summary (3–5 sentences) at the top
   - Section order matches purpose (sales-focused profile leads with customers + news, not legal structure)
   - Inline citations: `[Source: 10-K FY2025, p. 14]` or `[Source: company press release, 2026-03-12]`

7. **Risk & flag pass**
   - Sanctions screening (OFAC, EU, UK, UN) — surface any hits
   - Litigation pulls
   - Material press in last 12 months
   - Recent executive churn (turnover at C-level in <12 months is a signal)
   - Audit / accounting changes for public co
   - Trust-portal access (if security review is the purpose)

8. **What we couldn't find**
   - Explicit "Information not located" section — privacy is a finding; so are gaps
   - Suggested follow-up sources or paid databases

9. **Output**
   - Executive summary → identity → business → scale → leadership → products → customers → financials → tech → partnerships → news → risks → competitive → sources → gaps

## Source-attribution conventions

- Inline citations after the claim, footnote style or [Source: …] inline
- Date-stamp every source: `[LinkedIn, accessed 2026-05-21]`
- For URLs, capture the full URL + snapshot date (Wayback if the source is volatile)
- Triangulate when stakes are high: 2+ independent sources for any number you'd put in a board pack

## Output contract

```json
{
  "company": {
    "legal_name": "...",
    "dba": [],
    "hq": "San Francisco, CA",
    "country_of_incorporation": "Delaware, USA",
    "founded": 2014,
    "ownership": {"type": "public", "ticker": "ACME", "exchange": "NYSE"},
    "website": "https://example.com"
  },
  "executive_summary": "...",
  "business": {"model": "...", "segments": [], "geography": []},
  "scale": {
    "employees": {"value": 1840, "as_of": "2026-Q1", "source": "10-Q"},
    "revenue": {"value_usd_m": 412, "period": "FY2025", "source": "10-K"},
    "funding_total_usd_m": 280
  },
  "products": [],
  "customers": {"named_logos": [], "concentration_notes": "..."},
  "leadership": [
    {"name": "...", "title": "CEO", "since": "2021-04", "source": "company website"}
  ],
  "financials_brief": {},
  "technology": {"stack_signals": [], "certifications": ["SOC 2 Type II"]},
  "partnerships": [],
  "recent_news": [
    {"date": "2026-04-12", "type": "leadership", "headline": "...", "source": "Reuters"}
  ],
  "risks": [
    {"category": "litigation", "summary": "...", "source": "PACER, case #..."}
  ],
  "competitive_context": ["Beta Inc", "Gamma Co"],
  "sources_consulted": [
    {"type": "filing", "name": "10-K FY2025", "url": "...", "accessed": "2026-05-21"}
  ],
  "gaps": ["Customer concentration not disclosed publicly"],
  "as_of": "2026-05-21",
  "purpose": "sales",
  "depth": "standard"
}
```

## Edge cases & failure modes

- **Multiple companies same name** — disambiguate explicitly; do not merge profiles
- **Subsidiary vs parent confusion** — show the corporate tree; many subsidiaries don't file separately
- **Shell companies / opaque ownership** — flag and surface ultimate beneficial owner (UBO) where derivable; refuse to speculate
- **Private companies with thin public footprint** — say so; offer paid-database follow-ups (PitchBook, CB Insights)
- **Outdated sources** — flag age of every source; refuse to state old data as current
- **Non-English markets** — pull native-language press; translate but keep originals
- **Stealth / pre-launch companies** — minimal public data; lean on LinkedIn + founder interviews
- **Recently renamed / merged** — capture all prior names; tag which name a source refers to
- **Sanctions / OFAC hits** — surface prominently; do not produce sales briefings for sanctioned entities
- **Crisis / breach / scandal** — surface the most material recent event up front
- **Litigation pulls** — many companies have routine litigation; distinguish material from noise (party, amount, court, status)
- **Speculation about future** (forthcoming raise, planned IPO, will-be-acquired) — only repeat with attribution; never assert
- **PII / personal addresses of executives** — do not surface beyond what the company itself publishes
- **Politically exposed persons (PEP)** — flag for additional KYC review

## Disclaimers (always include)

- Generated from public sources; verify any material fact before relying
- Sources have publication dates; refresh for time-sensitive decisions
- Not legal, financial, or investment advice
- Negative inference from absence (e.g. "no litigation found") is bounded by the sources searched

## Related skills

- [[research-person]] — for executive deep-dives within the profile
- [[research-competitor]] — for head-to-head against another company
- [[research-market]] — to place this company in its market context
- [[research-news]] — for ongoing monitoring after the initial profile
- [[analyze-financials]] — for full financial deep-dive
- [[read-pdf]] / [[read-webpage]] — to ingest filings and pages
- [[write-memo]] / [[write-report]] — for the deliverable around this profile
