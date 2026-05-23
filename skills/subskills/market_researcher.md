---
name: market_researcher
description: Synthesize market size (TAM/SAM/SOM), growth, segmentation, value chain, key trends, and player landscape for a defined market. Use for go-to-market planning, investment theses, board education, strategic planning, and entry-decision support. Triangulates multiple analyst sources; surfaces uncertainty rather than fake precision.
---

# research-market

Build a structured market overview suitable for go-to-market planning, an investment thesis, or strategic decision input. Combines top-down analyst figures with bottom-up checks, surfaces methodology and uncertainty, and triangulates rather than picking the most flattering number.

## When to use

Invoke this skill when:
- A go-to-market team needs to size a market before committing resources
- An investor needs a sector primer / theses input
- A board needs market context for a strategy review
- A new entrant needs to map players, value chain, and dynamics
- A founder needs TAM/SAM/SOM for a fundraise (with the rigor to defend it)

For a single-competitor teardown use [[research-competitor]]; for a single company use [[research-company]].

## Inputs

- **market_definition** (required): be specific — "EU-based cloud-native data warehouses for mid-market" beats "data infrastructure"
- **geography** (optional): global, region, country list; default = US/global
- **time_horizon** (optional): historic + forecast years (e.g. 2020–2030)
- **purpose** (optional): `gtm`, `investment_thesis`, `entry_decision`, `board_education`, `competitive_strategy`
- **depth** (optional): `brief` (1–2 pages), `standard` (default, 4–8 pages), `deep` (10–20 pages with appendix)
- **angle** (optional): specific lens — "willingness to pay in healthcare", "regulatory tailwinds", "open-source threat"
- **output_format** (optional): `markdown` (default), `docx`, `presentation_outline`, `json`

## Extraction targets

### Definition & scope
- Precise market definition (what's in, what's out)
- Adjacent markets explicitly excluded
- Geography
- Time period
- Currency

### Sizing (TAM / SAM / SOM)
- **TAM (Total Addressable Market)**: total demand for the category globally
- **SAM (Serviceable Addressable Market)**: portion accessible given your model, geography, channel
- **SOM (Serviceable Obtainable Market)**: realistic share given resources, competition, sales motion
- For each: number, currency, year, source, methodology
- Show top-down (analyst figures) AND bottom-up (units × price, or accounts × ACV)
- Present a RANGE, not a point — analyst figures vary 2–5×

### Growth
- Historical CAGR
- Forward CAGR projections (multiple sources)
- Drivers of growth (demand-side and supply-side)
- Headwinds / risks to growth

### Segmentation
- By customer type (SMB / mid-market / enterprise)
- By vertical (healthcare, financial services, etc.)
- By geography
- By use case / job-to-be-done
- By price tier / packaging
- For each segment: size, growth, profitability, attractiveness

### Value chain
- Who creates / delivers / captures value
- Suppliers → producers → channel → end customers
- Where the margin sits
- Bottlenecks and gatekeepers

### Players
- Categorized: incumbents, challengers, niche / vertical specialists, emerging, adjacent
- For each top player: rough share if disclosed, positioning, customer base
- Defer head-to-head to [[research-competitor]]
- Note recent M&A activity (consolidation signal)

### Buying behavior
- Who buys (economic buyer, end user, decision committee size)
- Sales cycle length
- Average contract value / pricing models
- Procurement triggers
- Build vs buy decision drivers
- Switching costs

### Drivers & trends
- Technology shifts
- Regulatory changes
- Demand shifts (demographic, behavioral)
- Substitutes / disruption vectors
- Macro factors (interest rates, FX, geopolitics where material)

### Risks
- Demand shocks
- Regulatory risk
- Substitute / disruption risk
- Concentration risk (one vendor, one customer segment, one geo)
- Commoditization signals

### Investment & M&A signals
- Recent funding rounds in the space
- Notable exits
- Acquirer profiles
- Public co multiples
- IPO activity

### Customer voice (where accessible)
- G2 / Capterra / TrustRadius reviews
- Reddit / community sentiment
- Survey data (Gartner, Forrester)
- Job postings indicating buying

## Source playbook

| Source | Use for |
|---|---|
| Gartner / Forrester / IDC | Sizing, segmentation, vendor positioning (paid; treat with skepticism on numbers) |
| Public co 10-Ks | Player revenue, growth, segment commentary |
| S-1 filings | Best free TAM disclosures; sizing methodology |
| Earnings transcripts | Latest commentary on market dynamics |
| Government data (BLS, Eurostat, statistical offices) | Foundational denominators (employee counts, business counts) |
| Trade associations | Industry-specific data |
| Crunchbase / PitchBook / CB Insights | Funding & M&A flows |
| Reuters / Bloomberg / FT / WSJ | Trends, M&A, regulatory |
| McKinsey / BCG / Bain / Deloitte | Free thought leadership, sometimes sizing |
| OECD / World Bank / IMF | Macro and cross-country |
| Job posting volume (LinkedIn, Indeed) | Demand-side signal for talent intensity |
| Patent filings, academic publications | Tech-trend leading indicators |
| Customer reviews | Buying behavior, pain points |
| Reddit, Hacker News, niche forums | Practitioner sentiment |
| Regulatory filings | For regulated markets (FDA, FCC, etc.) |

Be skeptical of: pay-to-play "market reports" (often AI-generated; sizing is fabricated), single-source consultancy figures, blog posts citing other blog posts.

## Workflow

1. **Sharpen the definition**
   - Most market research goes wrong because the market wasn't defined precisely
   - Write a one-paragraph scope: in / out / geography / time / currency
   - Test the definition against 5–10 example products: does each fall clearly in or out?

2. **Two-pass sizing**
   - **Top-down**: pull at least 3 analyst / public-co sizing claims; record source, methodology, year, scope. Range, not point.
   - **Bottom-up**: build your own estimate — # of potential buyers × % adoption × ACV. Compare to top-down. Big divergence = something's wrong (either methodology or definition).
   - Reconcile: pick a defensible range and explain how you got there

3. **Player mapping**
   - List 15–30 named players across categories
   - Categorize by: incumbent / challenger / vertical / emerging / adjacent
   - For top 5–10, capture: positioning, customer base, public revenue if available, recent news
   - Visualize as a 2x2 or value-chain diagram

4. **Segmentation deep-dive**
   - For purpose=`gtm`, this is the most important section
   - Rank segments by attractiveness: size × growth × accessibility × competitive intensity × profitability
   - Identify the wedge segment (where you should attack first)
   - Surface segments to avoid

5. **Value-chain mapping**
   - Who pays whom for what
   - Margin pools at each stage
   - Choke points / gatekeepers
   - Where AI / open source / regulation is shifting margin

6. **Trends & disruption**
   - 3–5 most material trends with directional impact (positive / negative / mixed for the market)
   - Distinguish: structural shifts (durable) from cyclical noise
   - Identify the wildcards (low probability, high impact)

7. **Customer voice**
   - Pull G2/Capterra category review sentiment
   - Sample 50–100 community posts (Reddit, HN, vertical forums) for current pain points
   - Identify the "jobs to be done" reframing if applicable

8. **Risk register**
   - What kills this market? (demand evaporation, regulation, substitute, geopolitics)
   - Likelihood × impact rating; not catastrophizing but not pollyanna

9. **Triangulate before claiming a number**
   - For any TAM/CAGR/segment-share number you'd put in a board doc, verify 2+ sources
   - Note where sources diverge significantly
   - Default to ranges; avoid false precision ("$47.3B" implies more accuracy than you have)

10. **Output**
    - Definition & scope → TAM/SAM/SOM with methodology → growth → segmentation → value chain → players → buying behavior → trends → risks → investment activity → customer voice → sources & methodology → uncertainty

## Sizing rigor

**Top-down formula**: source × scope match × time adjustment
- Always normalize to your scope (analyst may report global, you want EU)
- Always normalize to your time period (project or de-project to your year)
- Always normalize to your currency (use period-average rate, not spot)

**Bottom-up formula**: # of buyers × adoption % × ACV
- # of buyers: official business counts (BLS NAICS, Eurostat NACE) filtered by industry/size
- Adoption %: by category maturity (early <10%, growth 10–50%, mature 50–90%)
- ACV: from pricing pages, sample contracts, public-co disclosure
- Triangulate against analyst figures; if 3× off, debug

**Don't fake precision**: "between $8B and $14B in 2026" is more honest than "$11.2B in 2026"

## Output contract

```json
{
  "market": {
    "definition": "Cloud-native data warehouses for mid-market (250-5000 employees) in NA + EU",
    "geography": ["US", "Canada", "UK", "DE", "FR", "NL"],
    "time": "2020-2030",
    "currency": "USD"
  },
  "sizing": {
    "tam_2025_usd_b": {"low": 18, "high": 26, "central": 22, "methodology": "Top-down: 3 analyst sources (Gartner, IDC, S-1 disclosure); bottom-up: 380K mid-market firms × 35% adoption × $165K ACV"},
    "sam_2025_usd_b": {"low": 7, "high": 11},
    "som_3yr_usd_b": {"low": 0.3, "high": 0.6}
  },
  "growth": {"historic_cagr_2020_2025": 0.27, "forward_cagr_2025_2030_range": [0.18, 0.24]},
  "segmentation": [
    {"segment": "Financial services mid-market", "size_usd_b": 5.2, "cagr": 0.22, "attractiveness": "High", "notes": "..."}
  ],
  "players": [
    {"name": "Snowflake", "category": "incumbent", "share_pct": "21-26%", "source": "10-K + Gartner MQ 2024"},
    {"name": "Databricks", "category": "incumbent", "share_pct": "16-20%", "source": "..."}
  ],
  "value_chain": "...",
  "buying_behavior": {"sales_cycle_months_median": 4, "acv_usd_median": 165000, "decision_committee_size": 5},
  "trends": [
    {"trend": "Open table formats shifting margin from compute vendors to storage", "direction": "negative for incumbents", "horizon": "2-3 yrs"}
  ],
  "risks": [
    {"risk": "Mega-clouds bundle and commoditize", "likelihood": "Medium", "impact": "High"}
  ],
  "investment_activity": {"recent_rounds": [...], "recent_exits": [...]},
  "customer_voice": "...",
  "sources": [
    {"type": "analyst", "name": "Gartner MQ 2024", "scope": "Global", "vintage": "2024-12"}
  ],
  "uncertainty_notes": ["Analyst sizing varies 2.1x across 3 sources; bottom-up lands in the middle"],
  "purpose": "gtm",
  "as_of": "2026-05-21"
}
```

## Edge cases & failure modes

- **Hype markets** (the latest "AI X") — analyst figures are speculative; lean heavily on bottom-up; flag uncertainty aggressively
- **Cross-border definitions** — what counts as the market differs by region (regulatory categories, distribution channels)
- **Vertical vs horizontal mismatch** — be clear whether you're sizing the horizontal product market or a vertical slice
- **Open-source disruption** — the paid market can shrink even as the category grows; size paid separately
- **Mega-cloud bundling** — when AWS/Azure/GCP add it as a feature, the standalone TAM can collapse
- **AI-generated market reports** — flood of low-quality reports; identify and exclude; rely on primary
- **Currency / FX shifts** — large markets distorted by recent FX; report in constant currency where possible
- **Regulated / restricted markets** — sanctions exposure; flag if part of TAM is non-addressable for compliance
- **Single-source figures** — never present one analyst's number as "the" market size
- **Forecasts beyond 5 years** — extremely uncertain; show wide ranges
- **Markets that don't exist yet** — bottom-up via analogs; explicit "this is a forecast based on category X"; do not present as established
- **Founder-friendly framing** vs. **investor-grade rigor** — both are valid but be transparent about which you're delivering

## Disclaimers (always include)

- Generated from public sources; verify any number used in commitment
- Market sizing is inherently uncertain; ranges reflect that
- Forecasts depend on assumptions; surface them
- Not investment advice

## Related skills

- [[research-company]] — for each named player
- [[research-competitor]] — for head-to-head teardowns
- [[research-news]] — for ongoing monitoring of the space
- [[research-regulation]] — when regulatory dynamics drive the market
- [[analyze-financials]] — for player financial deep-dives
- [[read-pdf]] / [[read-webpage]] — to ingest analyst reports and filings
- [[write-report]] — for the full market report
- [[write-presentation]] — for the leadership readout
- [[write-memo]] — for the GTM / entry-decision recommendation
