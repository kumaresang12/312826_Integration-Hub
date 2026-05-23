---
name: press_release_writer
description: Press releases in standard wire-service format — product launches, funding announcements, partnerships, executive appointments, M&A, milestones, awards. Use when the user needs an externally-distributable announcement with headline, dateline, lede, body, boilerplate, and media contact. Follows AP style and embargo conventions.
---

# write-press-release

Produce press releases that journalists will actually read and that legal will actually approve. A press release has a specific, century-old format. Follow it; deviate only with reason. Different from [[write-email]] (one-to-one) and [[write-memo]] (internal).

## When to use

Invoke this skill when:
- The user is announcing news to media or the public: product launch, funding, hire, partnership, milestone, M&A, award, event, customer win
- The output will be distributed via PR wire (Business Wire, PR Newswire, GlobeNewswire), pitched to journalists, or posted to a newsroom
- A regulated announcement (earnings, material change) is being drafted — flag for legal/IR review

## Inputs

- **announcement_type** (required): `product_launch`, `funding`, `hiring`, `partnership`, `acquisition`, `milestone`, `award`, `event`, `customer_win`, `earnings`, `personnel`
- **headline_news** (required): the single most important fact in plain language
- **organization** (required): name, location (HQ), one-line description
- **spokesperson** (optional): name + title + a real quote (or what they want to convey)
- **partner_org / customer / acquiree** (if applicable): name, one-line description, their spokesperson + quote
- **key_facts**: dollar amount, percentage, date, scale, geography
- **boilerplate**: standard company description block (provided, not invented)
- **media_contact** (required): name, title, email, phone (or PR firm)
- **distribution**: wire service, list of target reporters, embargo time
- **embargo** (optional): date/time and "EMBARGOED UNTIL …" line
- **dateline** (required): release city + release date (e.g. `SAN FRANCISCO, May 21, 2026`)
- **output_format** (optional): `markdown` (default), `docx`, `html` (newsroom-ready), `wire_txt` (plain text for wire submission)

## Standard structure

```
FOR IMMEDIATE RELEASE
[or:]
EMBARGOED UNTIL [DAY], [MONTH DD, YYYY], HH:MM AM/PM [TZ]

[HEADLINE — sentence case, ≤100 chars, concrete and specific]
[Subhead — optional, adds the most important supporting fact]

[CITY, MONTH DD, YYYY] — [Lede paragraph: who, what, when, where, why; ≤40 words; passes the "if a reader only reads this paragraph they have the news" test.]

[Second paragraph: the most important supporting detail — usually the "so what" or quantification.]

"[Quote from primary spokesperson — should sound like a person, not a marketing line. Avoid 'thrilled', 'delighted', 'excited' as the leading verb.]," said [Name], [Title] at [Company]. "[Optional second sentence of the quote that says something specific.]"

[Body paragraphs: 2–4 short paragraphs unpacking the details. Each paragraph one idea. Numbers with sources. Customer/partner quotes if relevant.]

["Quote from secondary stakeholder — customer, partner, investor, analyst — that corroborates the news.]," said [Name], [Title] at [Other Company].

[Optional: pricing, availability, timeline, ticker/listing details.]

[Optional: standard forward-looking statements disclaimer for material announcements.]

About [Company]
[Boilerplate — 60–100 words. Provided, not invented. Includes website.]

[If multiple orgs:]
About [Partner Company]
[Their boilerplate.]

Media Contact:
[Name]
[Title]
[Email] | [Phone]
[Optional PR firm line]

###
```

The `###` (or `-30-`) at the end is wire-service convention indicating "end of release".

## Headline rules

- Concrete > clever. "Acme raises $50M Series B to expand AI platform" beats "Acme accelerates the future"
- ≤100 chars (wire services often truncate at 110)
- Sentence case (not Title Case, not ALL CAPS)
- Lead with the company doing the action when SEO matters
- Include the news, not a teaser — journalists need to grok in 5 seconds

## Lede rules

- ≤40 words; one sentence ideal
- Answer who/what/when/where/why
- Include the dollar amount, percentage, date, or scale that makes the news newsworthy
- Pass the "single paragraph that could be picked up verbatim" test

## Quote rules

- One primary quote from your most senior relevant spokesperson
- One secondary quote from a customer/partner/investor if available
- Each quote attributable, named, titled, real
- Avoid: "thrilled", "delighted", "excited", "honored", "pleased" — empty intensifiers
- Avoid: marketing copy delivered as a quote — it sounds fake
- Good quotes either explain why this matters OR add a fact the body doesn't have

## Variants by announcement type

**Product launch**
- Lede: product, problem solved, GA date
- Body: pricing, availability, distribution, customers in early access
- Quote: customer first, exec second

**Funding**
- Lede: amount, round, lead investor, post-money valuation (if disclosed)
- Body: use of funds, traction metrics, prior round context
- Investor quote: ideally from the lead
- Disclose participating investors

**Hiring (executive)**
- Lede: name, role, start date, what they'll own
- Body: prior experience (2–3 lines), why now, what changes
- Quote from hiring CEO + the new exec
- Headshot referenced in media kit

**Partnership**
- Lede: who, what jointly being offered, available when
- Body: integration / commercial terms (carefully)
- Joint quote pair
- Joint boilerplate

**Acquisition / M&A**
- Standard disclosure language; flag for legal/IR review
- Lede: who acquired whom, terms (or "undisclosed"), expected close
- Body: strategic rationale, employee impact, integration plan
- Forward-looking statements disclaimer mandatory

**Earnings (public co)**
- DO NOT draft without IR/legal lead; use templated structure
- Include forward-looking statements & GAAP/non-GAAP reconciliations
- Conference call details

**Milestone (anniversary, scale, customer count)**
- Lede: the milestone with the number
- Body: why it matters (context, trajectory, what's next)
- Quote: customer / employee / exec
- Risk: don't over-hype — milestones can feel thin

## Workflow

1. **Confirm the news**
   - In one sentence, what is being announced?
   - If you can't say it concretely, the release isn't ready
   - Is this material? Embargoed? Coordinated with other parties?

2. **Verify the facts**
   - Numbers, dates, names, titles — every one needs a source
   - Get exact legal entity names, ticker symbols, valuation disclosure rules
   - Quotes need spokesperson approval before send

3. **Draft headline + lede first**
   - These do 80% of the work; if they don't work, redesign before writing body

4. **Body in inverted pyramid**
   - Most important first, then supporting, then context
   - Each paragraph one idea, 2–4 sentences

5. **Quotes pass**
   - Read each quote out loud; if it sounds like marketing copy, rewrite
   - Get sign-off from quoted persons (and their orgs if external)

6. **Boilerplate pass**
   - Use the official boilerplate verbatim; do not paraphrase
   - For partner releases, both boilerplates included

7. **Legal pass**
   - Material announcements (funding, M&A, exec changes at public co): flag for legal review
   - Forward-looking statements language required for some announcements
   - Avoid: superlatives ("the best", "industry-leading") without substantiation
   - Avoid: comparisons to named competitors without legal sign-off

8. **Distribution detail**
   - Embargo time + timezone explicit; communicated to recipients in advance
   - Wire service formatting requirements (Business Wire / PR Newswire have specific quirks)
   - Newsroom URL + multimedia (headshots, product images) linked

9. **Final checks**
   - Headline ≤100 chars
   - Lede ≤40 words
   - Dateline correct (release city, day-of date)
   - Media contact reachable on day of release
   - `###` terminator
   - Spell-check every proper noun

## Output contract

```json
{
  "release_status": "FOR IMMEDIATE RELEASE",
  "embargo": null,
  "headline": "Acme raises $50M Series B to expand AI platform",
  "subhead": "Lead investor: Sequoia; total funding to date $78M",
  "dateline": {"city": "SAN FRANCISCO", "date": "2026-05-21"},
  "lede": "...",
  "body_paragraphs": ["...", "..."],
  "quotes": [
    {"text": "...", "speaker": "...", "title": "...", "org": "Acme"},
    {"text": "...", "speaker": "...", "title": "...", "org": "Sequoia"}
  ],
  "boilerplate": [{"org": "Acme", "text": "..."}],
  "media_contact": {"name": "...", "email": "...", "phone": "..."},
  "multimedia": [{"type": "headshot", "url": "..."}],
  "disclaimers": ["forward-looking statements"],
  "distribution": ["Business Wire", "Direct pitch to TechCrunch, The Information"]
}
```

## Edge cases & failure modes

- **Public company / material non-public info** — flag immediately for IR/legal; never publish without sign-off
- **Co-issued release** — both parties' legal teams must approve; both boilerplates included; agree dateline and embargo
- **Embargo break risk** — pre-brief reporters under NDA; tight distribution list; clear embargo language
- **No real news** — push back; weak releases damage media relationships. Suggest a [[write-blog-post]] or social post instead
- **Awards / minor milestones** — keep short (≤300 words); journalists rarely cover
- **Crisis communication / breach disclosure** — different document; do not use product-launch tone; needs legal+comms lead
- **Localization** — translate carefully; keep proper nouns in source script with transliteration; ensure quotes hold meaning across languages
- **Forward-looking statements** — required for public companies; use the org's standard disclaimer verbatim
- **Disclosure thresholds** — funding amount disclosure, valuation, equity terms — only disclose what's been agreed; "undisclosed" is fine
- **Customer / partner quotes** — get written approval; preserve approved wording exactly

## Related skills

- [[write-email]] — pitch notes to reporters; embargo distribution
- [[write-memo]] — internal briefing for execs and sales before the release goes out
- [[write-summary]] — internal one-pager summarizing the release for employees
- [[write-presentation]] — investor / employee all-hands deck accompanying a major announcement
