---
name: news_researcher
description: Topic-scoped news monitoring and summarization — set up a watch on a company, person, market, regulation, technology, or event; pull and de-duplicate stories across sources; cluster into themes; surface what's material vs. noise. Use for daily/weekly briefings, competitive monitoring, deal/event tracking, and crisis horizon-scanning.
---

# research-news

Monitor and synthesize news within a defined topic scope. Different from [[research-topic]] (deep retrospective research) — this skill is time-windowed, recurrent, and prioritizes what's actually new or material. Output is a structured digest with clustering, source attribution, and a "what changed" framing.

## When to use

Invoke this skill when:
- A user wants a daily/weekly briefing on a company, sector, technology, regulation, person, or event
- Competitive intel needs ongoing tracking after the initial [[research-competitor]] teardown
- A deal team or BD function needs alerts on specific signals (M&A, exec changes, funding)
- A communications team needs media monitoring for a brand or executive
- A risk function needs horizon-scanning for emerging threats
- Crisis monitoring during an active incident or major event

## Inputs

- **scope** (required): topic, entities, keywords — be specific
- **time_window** (optional): default = last 24h for daily, last 7d for weekly; allow custom
- **frequency** (optional): one-off, daily, weekly, on-event-trigger
- **purpose** (optional): `executive_briefing`, `competitive_monitoring`, `deal_tracking`, `media_monitoring`, `risk_scanning`, `crisis_monitoring`
- **languages** (optional): default = English; specify for multilingual monitoring
- **regions** (optional): geographic scope
- **prior_digest** (optional): the previous digest, so the new digest emphasizes what changed
- **noise_filters** (optional): exclude press releases / opinion / certain outlets
- **must_include** (optional): specific outlets always to check
- **output_format** (optional): `markdown` (default), `email`, `slack`, `json`

## Extraction targets

### For each story
- Headline (original, not paraphrased)
- Source (outlet)
- Author (when relevant)
- Publication date + time
- URL
- One-sentence factual summary (not the outlet's framing)
- Story type (news / analysis / opinion / press release / blog / regulatory filing)
- Materiality (high / medium / low for the scope)
- Sentiment toward the subject (positive / neutral / negative)
- Confidence (verified / single-sourced / rumor)
- Related stories from other outlets (corroboration count)

### For the digest
- Headline summary (3–5 lines — the "if you read nothing else")
- Story clusters (multiple sources covering the same event = one cluster)
- New vs. continuing stories (vs. prior digest)
- Themes (what's trending across stories)
- Movers (entities that gained the most attention)
- Quiet signals (small stories that may matter — easy to miss)
- Notable absences (stories you'd expect that aren't there)
- Sentiment shifts
- Risk flags (regulatory, litigation, breach, executive departure, downgrade, etc.)

## Source playbook

| Tier | Examples | Use |
|---|---|---|
| Wire services | Reuters, AP, Bloomberg, AFP | First-line factual reporting |
| Tier-1 press | NYT, WSJ, FT, BBC, Bloomberg, The Economist | Quality reporting + analysis |
| Trade press | TechCrunch, The Information, Stat, Politico Pro, sector-specific outlets | Vertical-deep stories |
| Regulator releases | SEC, FTC, ICO, EDPB, sector regulators | Primary regulatory news |
| Earnings & filings | EDGAR (8-K, 10-Q), regional registries | Public-co material announcements |
| Press wires | Business Wire, PR Newswire, GlobeNewswire | Company-issued (lower credibility, not zero) |
| Court records | PACER, BAILII | Litigation events |
| Major newsletters | Specialist Substacks, industry roundups | Synthesized signal |
| Social | X (verified accounts), Threads, Mastodon, Bluesky | First-pass / breaking; corroborate before relying |
| Reddit / HN | Practitioner reaction | Sentiment signal |
| Wayback Machine | When stories get edited or pulled | Forensic backup |

Be cautious with: AI-generated "news" sites, single-source rumors, anonymized social posts presented as fact, stories repeated across outlets that all cite each other without a primary.

## Workflow

1. **Define the watch precisely**
   - Entities (exact names + aliases — "Meta" + "Facebook" + "FB" + "Instagram" + "WhatsApp")
   - Keywords (with synonyms and boolean operators where supported)
   - Exclusions (homonyms, irrelevant verticals)
   - Geographic scope
   - Language coverage

2. **Pull across sources**
   - Wire + Tier-1 + trade + regulators
   - For each, fetch new items since the prior digest (or within the time window)
   - Hand off web fetching to [[read-webpage]]; PDF filings to [[read-pdf]]
   - Respect paywalls and rate limits

3. **De-duplicate aggressively**
   - Same story is usually covered by 5–20 outlets
   - Cluster by event, not by source
   - Within a cluster, retain: the primary source (wire / first reporter), the most-detailed coverage, and any divergent angles
   - Drop syndicated copies

4. **Classify each story**
   - Type: news / analysis / opinion / press release / blog / filing
   - Apply heavier skepticism to press releases (they're sources' own framing) and opinion (one person's view)
   - Identify the actual primary source for each cluster (often a filing, court doc, or regulator release that downstream stories cover)

5. **Materiality filter**
   - Not all news is material; default filter:
     - High: anything that changes the entity's trajectory, leadership, valuation, regulatory standing
     - Medium: notable but not trajectory-changing (product launches, partnerships, mid-tier hires)
     - Low: routine coverage, color pieces, profile interviews
   - Purpose drives the threshold (a crisis-monitoring view includes lower-bar items than an executive briefing)

6. **Cluster into themes**
   - Group stories by underlying theme (e.g. "regulatory pressure", "leadership turbulence", "competitive pressure", "product cycle")
   - Themes that span multiple entities suggest broader signal
   - Trends matter more than individual stories

7. **What's changed (vs. prior digest)**
   - New stories: not present in last digest
   - Continuing stories: still active; note developments
   - Resolved / faded: previously active; no further coverage
   - Sentiment shifts: same story but framing has changed

8. **Find the quiet signals**
   - Small, single-outlet stories that may matter
   - Filings (8-K, regulatory actions, court dockets) that haven't yet made tier-1 press
   - Glassdoor / Blind / Reddit chatter that may foreshadow a story
   - Hiring posts indicating strategic shifts

9. **Notable absences**
   - When an expected event didn't happen ("Earnings call this quarter included no AI commentary — unusual after 4 quarters of heavy emphasis")
   - When competitors are quiet during a relevant news cycle
   - When a known issue stops being covered (resolution vs. burial)

10. **Sentiment & risk pass**
    - Track sentiment trajectory over time (rolling 7d / 30d)
    - Flag stories that touch: regulatory action, litigation, breach, executive misconduct, fraud, layoffs, downgrade, going-concern, recall, public safety
    - Crisis monitoring escalation: when story velocity (stories/hour) spikes

11. **Write the digest**
    - Headline summary at top (the BLUF — 3–5 lines)
    - Top stories by materiality (clusters, not individual stories)
    - Themes
    - What's new vs. continuing
    - Quiet signals
    - Notable absences
    - Risk flags
    - Sources + dates

## Digest templates by purpose

**Executive briefing (daily, 1 page)**
```
TOP STORIES
1. <Cluster 1 — 3 sentences + key sources>
2. <Cluster 2>

THEMES THIS WEEK
- <Theme>

WORTH NOTING
- <Quiet signals, single-source>

RISK FLAGS
- <If any>

NOT IN THE NEWS
- <Expected stories that didn't appear>
```

**Competitive monitoring (weekly, 2–3 pages)**
- Section per competitor; top 3 clusters per competitor
- Hiring / product / pricing / customer signals
- Material announcements
- Comparative framing where stories overlap (e.g. both launched same week)

**Deal tracking (event-driven)**
- M&A talks
- Funding events
- Leadership signals (often precede deals)
- Regulatory clearances
- Sources on deal terms

**Media monitoring (continuous)**
- Sentiment trajectory chart
- Story volume vs. baseline
- Top critical coverage with talking-point implications
- Recommended communications response (if requested)

**Crisis monitoring (hourly during active incident)**
- Story velocity
- Reach signals (which outlets, how prominent placement)
- Inaccuracies / corrections needed
- Twitter / regulator / customer reactions
- Recommended next move

## Output contract

```json
{
  "scope": {
    "entities": ["Acme Corp", "Acme Inc"],
    "keywords": ["acme platform", "...", "..."],
    "regions": ["global"],
    "languages": ["en", "de"]
  },
  "window": {"start": "2026-05-14T00:00Z", "end": "2026-05-21T00:00Z"},
  "headline_summary": "Acme had a heavy news week. Key items: (1) CFO departure announced Tue; (2) German competition authority opened investigation; (3) major customer renewal of $40M ARR reported in TechCrunch.",
  "story_clusters": [
    {
      "id": "C-1",
      "theme": "CFO departure",
      "headline": "Acme CFO steps down effective Q3; search underway",
      "materiality": "High",
      "type": "leadership",
      "sentiment": "negative",
      "first_reported": "2026-05-17T14:32Z",
      "primary_source": {"outlet": "Reuters", "url": "...", "date": "2026-05-17"},
      "corroboration_count": 14,
      "developments": [
        {"date": "2026-05-17", "summary": "Initial announcement via 8-K", "source": "..."},
        {"date": "2026-05-19", "summary": "Bloomberg names two candidates being considered", "source": "..."}
      ],
      "new_since_prior_digest": true
    },
    {
      "id": "C-2",
      "theme": "Regulatory investigation",
      "headline": "Bundeskartellamt opens preliminary investigation",
      "materiality": "High",
      "type": "regulatory",
      "sentiment": "negative",
      "..." : "..."
    }
  ],
  "themes_this_period": ["Leadership turbulence", "Regulatory pressure in EU"],
  "continuing_stories": [{"id": "C-old-42", "summary": "...", "delta": "Faded; no new coverage"}],
  "quiet_signals": [
    {"signal": "Posted 14 senior sales reqs in DACH this week (vs ~3 typical)", "source": "LinkedIn job board", "implication": "EMEA push imminent"}
  ],
  "notable_absences": ["No Q1 customer-count update in any earnings-adjacent commentary — unusual"],
  "risk_flags": [
    {"category": "regulatory", "summary": "Bundeskartellamt investigation may invite EU-wide attention", "recommended_review": true}
  ],
  "sentiment_trajectory": {"7d_avg": -0.22, "vs_prior_period": -0.15},
  "sources_consulted": 47,
  "sources_excluded": [{"type": "press_release", "count": 12}],
  "as_of": "2026-05-21T08:00Z",
  "next_digest_window": "2026-05-22T08:00Z"
}
```

## Edge cases & failure modes

- **Echo-chamber stories** (all outlets citing one outlet citing one tweet) — flag and trace to primary; do not weight by count
- **AI-generated news sites** — proliferating; identify by patterns (no bylines, templated structure, generic stock images, content-farm domain) and exclude
- **Misinformation events** — known false stories may spread widely; mark explicitly; cite fact-checks
- **Hyperlocal stories** — relevant only to specific markets; include only if in scope
- **Languages** — non-English coverage often surfaces stories earlier (especially regulatory in EU/APAC); ensure coverage
- **Embargo breaks** — some stories appear before their official embargo; treat as a signal (corroboration coming)
- **Paywalled key sources** — note inability to fully read; rely on headline + lede; recommend access
- **Deleted / corrected stories** — use Wayback for forensic record; flag if material was retracted
- **Naming collisions** — entity name shared with unrelated subject (e.g. "Apple" the fruit company); ensure disambiguation by context
- **Spam / promo coverage** — paid placement disguised as news; identify by repetition + outlet pattern
- **Astroturfing / coordinated coverage** — multiple outlets publishing nearly identical pieces simultaneously; flag
- **Crisis fatigue** — during fast-moving stories, signal-to-noise drops; raise threshold; lean on wires + regulators
- **Stalking pattern** — when "monitoring" is targeted at a private individual without business basis, refuse; see [[research-person]] guardrails
- **Reputation laundering attempts** — when the subject of monitoring is the requester themselves and asks to suppress / minimize negative items, treat normally; do not collude in burying material
- **Markets / sectors with manipulated information environments** — apply extra skepticism (penny-stock pump campaigns, geopolitical IO)
- **Prior digest missing** — first-run digest is broader; subsequent digests should emphasize change

## Disclaimers (always include)

- Generated digest; verify any material claim against primary sources before acting
- Coverage reflects sources searched within the time window — absence in digest is not absence in the world
- Sentiment scoring is approximate
- Not investment, legal, or PR advice

## Related skills

- [[research-company]] / [[research-person]] / [[research-competitor]] — for the foundational profile that monitoring builds on
- [[research-market]] — for the sector context behind sector-level news
- [[research-regulation]] — when news is regulator-driven
- [[research-topic]] — for deeper retrospective on a topic that emerged from news
- [[read-webpage]] — to ingest articles
- [[read-pdf]] — to ingest filings
- [[analyze-feedback]] — when monitoring social / community sentiment streams
- [[write-summary]] — for the executive-summary version of the digest
- [[write-email]] — to deliver the digest
- [[write-memo]] — for crisis-response recommendations driven by monitoring
