---
name: person_researcher
description: Profile an executive, prospect, candidate, board member, or public figure from public sources — current role, background, achievements, publications, speaking, network, recent activity, and conversation hooks. Use for sales call prep, candidate sourcing, board diligence, journalism background, and pre-meeting briefings. Privacy-aware by default.
---

# research-person

Build a structured, cited profile of an individual from public sources only. Output is a briefing — career history, current focus, public statements, accomplishments, and conversation starters — for a specific business purpose. Privacy-aware: only profiles people in their public/professional capacity; refuses targeted surveillance of private individuals.

## When to use

Invoke this skill when:
- A salesperson needs pre-meeting briefing on a prospect or buyer
- A recruiter or executive search team needs background on a candidate
- A board / investor needs diligence on a key person (CEO, founder, fund manager)
- A journalist needs background on a public figure
- A speaker / interviewer needs preparation
- A new hire / new manager needs to understand their leadership chain

## Scope & guardrails

- **Public capacity only**: roles, professional achievements, public statements, published work
- **No private investigation**: do not aggregate home address, family details, daily routine, vehicle, or other surveillance signals — even if findable
- **Sensitive attributes**: never infer or assert religion, political views, sexual orientation, health, family status unless the person has publicly spoken about it AND it's directly relevant to the stated purpose
- **PEPs and sanctions**: screen by default; surface hits prominently
- **Minors**: do not profile
- **Refuse**: doxxing requests, stalking patterns, "find personal contact info" without a legitimate business basis

If the request looks adversarial (ex-partner, dispute, harassment context), decline and explain why.

## Inputs

- **person_name** (required)
- **disambiguators** (optional): current company, LinkedIn URL, location, role
- **purpose** (required): `sales_prep`, `candidate_sourcing`, `board_diligence`, `executive_search`, `journalism`, `meeting_prep`, `speaker_prep`
- **angle** (optional): specific lens — "their views on AI safety", "their M&A track record"
- **depth** (optional): `brief` (≤1 page), `standard` (default 1–2 pages), `deep` (3–5 pages)
- **as_of_date** (optional): default = today
- **output_format** (optional): `markdown` (default), `docx`, `json`, `talking_points`

## Extraction targets

### Identity & current role
- Full name + any commonly-used variations
- Current title + organization + tenure in role
- Location (city/region — not address)
- Reporting line if disclosed

### Career history
- Roles, companies, dates, scope (team size / region / P&L where stated)
- Founding history (any companies founded, exits)
- Board roles (current and prior)
- Advisor / investor roles where public

### Education
- Degrees, institutions, dates
- Notable honors / fellowships
- Continuing education only if relevant (e.g. executive programs at INSEAD/Stanford GSB)

### Public output
- Publications (books, papers, articles authored)
- Conference talks, podcast appearances
- Op-eds, opinion pieces
- Open-source contributions, patents
- Social: public posts (LinkedIn, X, Mastodon, blog) — recent and substantive ones, not casual

### Achievements & recognition
- Major awards, industry recognition
- Notable deals, exits, IPOs led
- Quantified impact when stated publicly ("scaled team from 10 to 200", "led $500M acquisition")

### Network & affiliations
- Mutual connections if explicitly listed
- Industry associations, memberships
- Charitable / nonprofit involvement (where public)

### Recent activity (last 12 months)
- Job change
- Notable speeches / publications
- Public funding / deals associated
- Media appearances

### Topics they care about
- Inferable from publications, posts, talks
- Stated values / themes (when they say "I care about X")

### For sales prep specifically
- Likely priorities given role + recent activity
- Stated pain points / challenges (from interviews, posts)
- Mutual connections / warm introductions available
- Conversation hooks: shared interests, recent news, recent posts

### Risk flags
- Sanctions / PEP screening (OFAC, EU, UK)
- Material public litigation or enforcement actions in their professional capacity
- Public controversies relevant to the purpose

## Source playbook

| Source | Use for |
|---|---|
| LinkedIn | Career history, education, recent activity, network |
| Personal website / blog | Their own framing of self |
| Company bio page | Official title + framing |
| Crunchbase | Investor / founder roles, board positions |
| PitchBook | Deal track record (investors, ops execs) |
| Conference programs / YouTube | Talks, panels |
| Podcast directories | Appearances + transcripts via [[read-audio]] |
| Patent offices | IP if relevant |
| SEC EDGAR | Public co execs — comp, ownership, related-party transactions, insider trades |
| Court records | Litigation (only when material) |
| News archives | Press coverage |
| Books / publishers | Authored work |
| X / Mastodon / Threads | Recent thinking — sample broadly, don't quote unrepresentative posts |
| Substack / Medium | Long-form thinking |
| OpenAlex / Google Scholar | Academic publications + h-index where relevant |
| Wikipedia | Stable summary for public figures (verify primary sources) |

Do NOT use: people-search aggregators, data brokers, ancestry sites, dating sites, leaked databases.

## Workflow

1. **Disambiguate**
   - Many "John Smith"s exist; confirm via current employer / role / LinkedIn URL
   - If still ambiguous, ask the user before going deep
   - Capture canonical handle + LinkedIn URL for traceability

2. **Plan by purpose**
   - Sales prep: current role → priorities → recent activity → conversation hooks
   - Candidate sourcing: career trajectory → scope → publications → mobility signals
   - Board diligence: history → track record → public conduct → conflicts → PEP / sanctions
   - Journalism: career → public statements → controversies
   - Meeting prep: focus on what's relevant to the meeting topic

3. **Fetch primary sources in order**
   - Their LinkedIn (or equivalent)
   - Their personal site / blog / Substack
   - Their employer's bio page
   - Their published work (most cited / most recent)
   - Their public speaking
   - News in last 12 months

4. **Corroborate biographical claims**
   - Dates and roles across LinkedIn vs company bio vs prior employer announcements
   - Education claims: verify against alumni directories or commencement programs if material (board diligence) — otherwise accept LinkedIn

5. **Identify what they care about**
   - Themes recurring across their talks, posts, interviews
   - Distinguish: stated values vs. inferred from behavior
   - Quote sparingly and accurately — short snippets with full context links

6. **Sales-prep specifics (when purpose=`sales_prep`)**
   - Map: their role's typical priorities + their company's current focus (from [[research-company]]) + their recent statements → likely top-3 priorities
   - Identify warm-intro paths through mutual connections
   - Surface 2–3 conversation hooks (recent post, talk, shared interest)
   - Suggest opening questions they're likely to engage with
   - Note: never invent quotes or paraphrase aggressively

7. **Risk pass**
   - PEP / sanctions screening (especially for board/financial roles)
   - Litigation pulls (PACER, CourtListener) for material professional matters
   - Public controversies surfaced if directly relevant
   - Reputation signals proportional to the purpose; not gossip

8. **Privacy filter**
   - Strip anything that smells like surveillance (home info, family, routine)
   - Surface only public posts that are substantive — not personal/casual ones
   - Apply minimum-necessary principle: include what serves the stated purpose; omit the rest

9. **What we couldn't find**
   - Be explicit about gaps
   - Recommend whether to engage (e.g. "ask in the meeting") or paid databases

10. **Output**
    - Headline summary (3 sentences)
    - Current role + brief context
    - Career trajectory
    - Themes they engage with
    - Recent activity
    - Conversation hooks / talking points (purpose-dependent)
    - Risk flags (if any)
    - Sources + gaps + disclaimers

## Output contract

```json
{
  "person": {
    "name": "Dr. Jane Doe",
    "current_title": "VP Platform Engineering",
    "current_org": "Acme Corp",
    "tenure_in_role_months": 18,
    "location": "Austin, TX",
    "linkedin": "https://linkedin.com/in/janedoe-eng"
  },
  "headline": "Platform leader who built Acme's k8s migration from greenfield to 10M MAU; previously infra at Beta and engineering at university Y. Active speaker on platform engineering and reliability.",
  "career": [
    {"title": "VP Platform Engineering", "org": "Acme Corp", "start": "2024-12", "end": null, "scope": "Team of ~70", "source": "LinkedIn"}
  ],
  "education": [{"degree": "PhD CS", "institution": "Univ. of Texas", "year": 2009}],
  "publications": [
    {"title": "...", "venue": "QCon SF 2024", "url": "..."}
  ],
  "themes": ["platform engineering", "reliability culture", "internal developer platforms"],
  "recent_activity": [
    {"date": "2026-04", "type": "talk", "title": "...", "url": "..."}
  ],
  "for_sales_prep": {
    "likely_priorities": ["IDP rollout to Q3", "Mean-time-to-recovery targets"],
    "conversation_hooks": ["Spoke about platform engineering ROI at QCon last month", "Shared post about engineering productivity metrics"],
    "mutual_connections": ["Alice Smith (your AE Mark used to work with)"]
  },
  "risk_flags": [],
  "sources_consulted": [
    {"type": "linkedin", "url": "...", "accessed": "2026-05-21"}
  ],
  "gaps": ["No public statement on AI tooling philosophy"],
  "as_of": "2026-05-21",
  "purpose": "sales_prep",
  "depth": "standard",
  "privacy_notes": "Public-capacity research only. Personal details excluded."
}
```

## Edge cases & failure modes

- **Common name / multiple people** — disambiguate before proceeding; ask user if ambiguous
- **Person with thin public footprint** — be brief; do not pad with speculation
- **Stealth / leaving / about to be announced** — confirm public-ness before referencing
- **Two LinkedIn profiles, one stale** — pick the current one (cross-check with company bio)
- **AI-generated content under their name** (ghostwritten thought leadership) — attribute conservatively; "associated with" rather than "wrote"
- **Public-figure controversies** — surface if directly relevant to purpose; refuse to amplify gossip
- **Adversarial context detected** (ex-partner research, harassment patterns, doxxing requests) — decline; explain
- **Minors** — refuse
- **Private individuals** (non-public roles) — restrict to absolute minimum required for legitimate business; consider whether the request is appropriate
- **Sanctions / PEP screening hits** — surface immediately; recommend KYC team handle
- **PII / contact info requests** — beyond a publicly listed work email or social handle, do not retrieve
- **Reputation laundering attempts** (the subject is the one asking) — treat normally; do not collude in burying material
- **Speculative inferences from photos / lifestyle** — never
- **Inferred demographics** (age from grad year, etc.) — only if relevant and stated by the person

## Disclaimers (always include)

- Generated from public sources only
- Not a background check; not legal or KYC advice
- Quotes/positions may be outdated; verify before relying
- Use only for the stated purpose; respect the subject's privacy

## Related skills

- [[research-company]] — for the org they work at
- [[research-news]] — for ongoing monitoring after first profile
- [[read-pdf]] / [[read-webpage]] / [[read-audio]] — to ingest their published work
- [[write-email]] — for outreach drafted with the briefing's hooks
- [[write-summary]] — for a tight pre-meeting one-pager
- [[analyze-resume]] — when the user has an actual CV to assess (not public research)
