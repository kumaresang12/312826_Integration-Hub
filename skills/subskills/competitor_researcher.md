---
name: competitor_researcher
description: Build a competitive teardown — product, pricing, positioning, customers, GTM, technology, hiring, financial health, and strategic vulnerabilities — against a named competitor (or set). Use for win/loss prep, battlecards, product positioning, board competitive reviews, and competitive strategy. Produces a head-to-head view, not a generic company profile.
---

# research-competitor

Tear down a competitor (or a set of them) in head-to-head form. Different from [[research-company]] (general profile): this skill is opinionated and comparative. Output is suitable for sales battlecards, product positioning decks, and strategy reviews. Designed to find where competitors are strong, where they're vulnerable, and where you should compete vs. concede.

## When to use

Invoke this skill when:
- Sales needs a battlecard for a competitor showing up in deals
- Product needs to position against a specific incumbent or challenger
- Strategy / leadership needs a head-to-head review for a board meeting
- A win/loss postmortem needs competitive context
- Pricing / packaging needs comp benchmarking
- A market entry decision needs the "who blocks us" view

For a single-company generic briefing use [[research-company]]; for the whole landscape use [[research-market]].

## Inputs

- **competitor_name** (required): name + identifier; can be a list of 2–5 for parallel teardowns
- **our_org** (optional): the entity comparing against (for explicit head-to-head)
- **deal_context** (optional): for sales — segment, geo, use case, key buyer
- **purpose** (optional): `battlecard`, `positioning`, `board_review`, `win_loss`, `pricing_benchmark`, `entry_decision`
- **depth** (optional): `brief` (1–2 pg per competitor), `standard` (default, 3–6 pg), `deep` (10+ pg with appendix)
- **angle** (optional): "their security story", "their pricing in EU", "their channel strategy"
- **output_format** (optional): `markdown` (default), `xlsx` (comparison matrix), `battlecard`, `presentation_outline`, `json`

## Extraction targets

### Identity & scale
- (Inherit core company facts from [[research-company]]; this section is summary only)
- Founded, HQ, ownership, ticker if public
- Headcount, headcount trend
- Revenue (if disclosed) and growth
- Funding (if private)

### Product
- Major products / SKUs / editions
- Core capabilities — feature-by-feature where comparable
- Recent launches & their reception
- Public roadmap signals (job postings, eng blog, customer commentary, conference talks)
- Architectural choices (deployment models, integrations, multi-tenant vs single-tenant)
- API / extensibility / ecosystem story

### Pricing & packaging
- Public pricing pages (capture as of date)
- Tiers / editions; what gates each tier
- Discount patterns (from G2 / customer reviews, channel partners)
- Free / trial / open-source motion
- Land/expand mechanics
- Commercial terms (annual prepay, multi-year discounts, ramp deals)

### Positioning
- One-line value proposition
- Hero customer outcomes featured
- Marketing themes / messaging pillars
- Personas / segments they target
- Categories they claim (Gartner MQ position, analyst quadrants)
- Win themes (what they argue makes them special)

### Customers
- Named logos
- Customer count if disclosed
- Anchor verticals
- Anchor geographies
- Notable wins (and losses if publicly known)
- Reference quotes from website / case studies
- NPS / G2 / Capterra signals

### Go-to-market
- Sales motion (PLG / inside / field / partner / hybrid)
- Channel strategy (direct, MSP, SI partners, marketplace)
- Geographic coverage and gaps
- Pricing motion (transparent vs custom)
- Marketing engine (events, content, paid, ABM)

### Tech & engineering
- Public tech stack signals (job postings, eng blog, GitHub, BuiltWith)
- Open source posture
- Security & compliance certifications
- Data residency options
- Patents
- Engineering culture signals (talks, blog cadence)

### People
- Key executives — recent hires or departures
- Sales leadership stability
- Engineering leadership stability
- Notable advisors / board
- Glassdoor signals (treat as anecdotal)

### Financial health
- Public: revenue, growth, profitability, cash runway
- Private: last raise, valuation, burn signals (recent layoffs, hiring freezes, expansion)
- Critical question: are they accelerating or contracting?

### Hiring signals (leading indicator)
- Open reqs by function: heavy sales hiring → push mode; heavy product/eng → build mode; heavy ops → scale mode
- Geographic expansion via job posts
- AI / ML / specific tech investments visible in JD content

### Wins & losses against us (if our_org provided)
- Public mentions of head-to-head deals
- Pattern of where they win vs us
- Pattern of where we win vs them
- Common objections customers raise about them
- Common objections they raise about us

### Strategic vulnerabilities
- Where they're under-invested (geo, segment, vertical, feature)
- Recent missteps (failed launches, exec churn, customer churn signals)
- Concentration risk (one big customer, one big vertical)
- Tech debt signals (long downtime history, slow shipping cadence)
- Pricing exposure (free tier eating mid-tier? Multi-cloud bundle threat?)
- Cultural / talent risk (key person dependencies, Glassdoor red flags)

### Strategic strengths (don't ignore — battlecards lose credibility if they're one-sided)
- Where they're objectively strong
- Concede gracefully on those points; redirect to your strengths

## Source playbook

Most of [[research-company]]'s sources apply, plus:

| Source | Use for |
|---|---|
| G2, Capterra, TrustRadius, Gartner Peer Insights | Customer comparison reviews — gold for win/loss |
| Reddit, Hacker News, niche communities | Practitioner honest assessment |
| Their customer case studies | Hero outcomes + buyer titles (helps targeting) |
| Their pricing page (snapshot dated) | Pricing structure |
| Their changelog / what's new | Shipping velocity |
| Their job postings | Hiring direction; tech-stack tells |
| Their engineering blog | Architecture; team capability; cultural signals |
| Their conference presence | Strategic priorities |
| Their open-source repos | Where they invest |
| Their podcast / executive interviews | Strategy signals direct from leadership |
| Analyst reports (MQ, Wave, etc.) | Positioning vs us |
| Public earnings calls (if public) | Direct competitive commentary |
| Win/loss tools (Klue, Crayon, Owler if customer has) | Aggregated competitive intel |
| Wayback Machine | Pricing/positioning evolution over time |

## Workflow

1. **Define the head-to-head**
   - Who are we comparing against — them alone, or them in the context of a specific deal/segment?
   - What's the audience for this output (AE in a deal? Board? Product team?)
   - Different audiences need different emphases

2. **Scope ethically**
   - Public sources only
   - No social engineering, no fake accounts, no scraping behind logins where ToS prohibit
   - Don't infringe on trade secrets or attempt to recruit insider info
   - Don't induce employees to disclose confidential info

3. **Run the company-profile pass first**
   - Lean on [[research-company]] for the foundational facts
   - Layer comparative analysis on top

4. **Product deep-dive**
   - Feature/capability matrix vs your product (when our_org provided)
   - Sample their UX (free trial / sandbox / demo) — only if their ToS permits
   - Capture screenshots / behaviors with timestamps
   - Read recent release notes
   - For each major capability: who's stronger, who's weaker, source

5. **Pricing teardown**
   - Capture pricing page on snapshot date
   - Reconstruct effective pricing from review sites and customer mentions ("we paid $X for Y seats")
   - Build a per-seat / per-unit / per-ACV comparison
   - Identify their pricing levers (what's free, what's gated, what's overage)

6. **Customer review mining**
   - Pull G2/Capterra reviews from last 12 months
   - Theme them: what customers love, what frustrates them, why they switch in/out
   - These are the most honest signal you'll get without a customer interview
   - Cross-reference with vertical / size to surface segment-specific pain points

7. **Hiring & momentum signal**
   - Open req counts by function and geo
   - Year-over-year headcount trend (LinkedIn-based)
   - Recent senior departures or hires
   - Funding / runway state

8. **Win/loss patterns (when our_org provided)**
   - Where do they typically beat us? (segment, geo, feature, price, brand, channel)
   - Where do we typically beat them?
   - Common customer objections to them
   - Common customer objections to us they exploit
   - This drives the actual battlecard

9. **Vulnerability + strength assessment**
   - 3–5 vulnerabilities (places they're weak or exposed)
   - 3–5 strengths (where they're genuinely strong)
   - Concede strengths; pivot to differentiation
   - Honest battlecards win deals; dishonest battlecards get exposed

10. **Strategic call (when purpose=`board_review` or `entry_decision`)**
    - Are they a serious long-term threat or noise?
    - Where will they be in 12–24 months given trajectory?
    - What's the response: compete, partner, ignore, acquire?

11. **Output**
    - Headline competitive read (3 sentences)
    - Comparison matrix
    - Section-by-section teardown
    - Battlecard talking points (purpose-dependent)
    - Strategic vulnerabilities
    - Strategic strengths
    - Recommended responses
    - Sources + dates + disclaimers

## Battlecard format (purpose=`battlecard`)

Short, action-oriented, one-page:

```
COMPETITOR: <name>
WHEN YOU MEET THEM: <signals you're in a competitive deal>
THEIR PITCH: <what they say>
WHERE THEY WIN AGAINST US: <honest>
WHERE WE WIN AGAINST THEM:
  • <Differentiator 1 — with proof point>
  • <Differentiator 2>
  • <Differentiator 3>
LANDMINES TO SET (questions to ask):
  • <Question 1 that surfaces their weakness>
  • <Question 2>
OBJECTIONS THEY RAISE ABOUT US (and how to handle):
  • Objection: <X>  →  Handle: <Y>
PROOF POINTS:
  • <Customer A, vertical X, outcome Y>
PRICING NOTE: <key pricing dynamic>
LAST UPDATED: <date> · <source>
```

## Output contract

```json
{
  "competitor": {"name": "Beta Inc", "type": "incumbent", "deal_context": "..."},
  "headline": "Beta is the incumbent in mid-market FinServ; strong on integrations and brand, weaker on TCO and API extensibility. Slowing growth visible in recent layoffs.",
  "comparison_matrix": [
    {"dimension": "Pricing transparency", "us": "Public", "them": "Custom", "verdict": "us"},
    {"dimension": "Salesforce integration depth", "us": "Bidirectional sync, 3 objects", "them": "Bidirectional sync, 8 objects + workflows", "verdict": "them"}
  ],
  "product": {"strengths": [...], "weaknesses": [...], "recent_launches": [...]},
  "pricing": {"page_snapshot_date": "2026-05-15", "tiers": [...], "effective_acv_range_usd": [40000, 220000]},
  "positioning": {"value_prop": "...", "themes": [...], "categories": [...]},
  "customers": {"named_logos": [...], "anchor_verticals": ["FinServ", "Insurance"]},
  "gtm": {"motion": "field+partner", "channel": [...]},
  "tech": {"stack_signals": [...], "compliance": ["SOC 2", "ISO 27001"]},
  "financial_health": {"revenue_signal": "~$280M run-rate (estimate)", "trend": "decelerating", "recent_events": ["Q1 layoffs 8%"]},
  "hiring_signals": {"open_reqs": 142, "function_mix": "60% sales, 25% engineering", "implication": "Push for revenue; product investment slowing"},
  "win_loss_pattern": {
    "where_they_win": ["Salesforce-deep workflows", "Risk-averse FinServ buyers", "RFPs with incumbent-preference"],
    "where_we_win": ["Mid-market w/ open API needs", "Multi-cloud requirements", "Faster procurement"],
    "common_objections_to_them": ["Pricing opacity", "Slow innovation cadence"],
    "common_objections_they_raise_about_us": ["Smaller company; long-term viability", "Less SF depth"]
  },
  "vulnerabilities": [
    {"area": "Innovation velocity", "evidence": "Engineering hires down 32% YoY; 2 product launches in last 18 mo vs 6 in prior 18", "exploit": "Position our shipping cadence + roadmap visibility"}
  ],
  "strengths": [
    {"area": "Brand & analyst position", "evidence": "Top-right Gartner MQ 4 years running", "response": "Concede; differentiate on TCO and time-to-value"}
  ],
  "battlecard": "...",
  "recommended_strategy": {"category": "Compete head-to-head in mid-market FinServ; Concede F500 large-deal RFPs to focus resources"},
  "sources": [
    {"type": "g2", "url": "...", "accessed": "2026-05-21", "n_reviews_sampled": 84}
  ],
  "as_of": "2026-05-21",
  "purpose": "battlecard"
}
```

## Edge cases & failure modes

- **They have multiple products** — split teardown by product line; treat each as a sub-competitor
- **Ethics around free trials** — only use their product per their ToS; do not create fake accounts or scrape behind login
- **No insider information** — never accept, never solicit; do not engage employees under false pretense
- **Outdated review data** — G2 reviews from 2 years ago may be stale; weight by recency
- **Astroturfed reviews** — common pattern; identify clusters of similar-wording 5-star reviews around launch dates
- **Public vs private comparison apples/oranges** — public co data is richer but stricter SEC framing; private co data is sparser
- **Competitor recently pivoted / repositioned** — surface the pivot; their old positioning is misleading
- **Acquired by larger entity** — flag; pricing/roadmap/people often change post-acquisition
- **Single deal vs general competitive view** — battlecards are general; for a specific deal, layer in deal-specific buyer context
- **Our_org bias** — confirmation bias produces useless battlecards; deliberately seek disconfirming evidence about your own product
- **Strengths-deficit framing** — battlecards that pretend the competitor has zero strengths get rejected by buyers; honest framing wins
- **Outdated battlecards** — date-stamp and recommend refresh cadence (quarterly for active deals, faster for fast-moving categories)
- **Foreign-language presence** — pull native-language case studies and press for non-English markets

## Disclaimers (always include)

- Generated from public sources; do not represent as insider information
- Competitive intelligence is point-in-time; refresh quarterly minimum for active battlecards
- Honest framing is more durable than hostile framing — your sellers will be cross-examined
- Not legal advice; respect IP and ToS

## Related skills

- [[research-company]] — for the underlying company profile
- [[research-market]] — for the broader landscape
- [[research-news]] — for ongoing monitoring
- [[research-person]] — for key executives at the competitor
- [[analyze-financials]] — when public
- [[analyze-feedback]] — to systematically mine their review data
- [[write-presentation]] — for board competitive reviews
- [[write-memo]] — for strategic recommendations from the teardown
