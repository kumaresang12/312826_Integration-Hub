---
name: announcement_communicator
description: Internal announcements — product launches (internal), org changes, policy updates, exec hires/departures, M&A, system rollouts. Produces well-staged comms (pre-brief, all-hands message, FAQ, manager talking points). Use to land any internal news that requires consistent messaging across an org.
---

# communicate-announcement

Plan and write internal announcements so the news lands consistently, leaders are prepped, employees get answers, and downstream comms align. Different from external comms ([[write-press-release]]) and crisis comms ([[communicate-crisis]]) — this is for ordinary internal news.

## When to use

Invoke this skill when:
- An internal product launch needs internal go-to-market
- An org change (reorg, leadership change, layoffs) needs to be announced
- A policy change needs broad rollout (return-to-office, benefits, security)
- A new exec joining needs an announcement
- M&A or major partnership needs internal landing
- A system / process rollout (chains to [[plan-rollout]]) needs internal comms package

## Inputs

- **announcement** (required): what's being announced — clear and specific
- **why_now** (required): the reason / context
- **audience** (required): all-hands / function / team / specific cohort
- **sensitivity** (required): routine / sensitive / restricted
- **timing**: announce date + time; coordinated with what other events
- **impact** (required): what changes for employees (jobs, comp, location, process, identity)
- **decision_makers**: who approved (for attribution)
- **leak_risk** (optional): higher → more pre-staging, narrower pre-briefs
- **output_format** (optional): `package` (default — all artifacts), individual: `all_hands_email`, `manager_talking_points`, `faq`, `slack_post`, `intranet_article`

## Standard package contents

For non-trivial announcements, produce all of these:

1. **Pre-brief deck / memo** — for senior leaders ahead of broader announce
2. **All-hands email / message** — from the right sender, at the right time
3. **All-hands meeting talking points** (optional) — if live announcement
4. **FAQ** — anticipated questions + answers
5. **Manager talking points** — for cascade conversations
6. **Affected-cohort communication** — direct messages to people whose job/team/comp changes
7. **Slack / intranet post** — landing place for ongoing reference
8. **Customer / partner messaging** (if affects external) — separately drafted with [[write-email]] / [[write-press-release]]
9. **Press / public messaging** (if public) — drafted with [[write-press-release]]

## Workflow

1. **Define the news in one sentence** — "We are doing X effective Y because Z"
2. **Map who needs to know what, when**
   - Step 0: decision approvers, legal, HR if relevant
   - Step 1: directly affected individuals (people whose role changes)
   - Step 2: their managers / closest team
   - Step 3: broader team / function
   - Step 4: all-hands
   - Step 5: external (if applicable)
   - Sequence is critical for sensitive announcements
3. **Cascade timing**
   - For high-impact news, sequence over hours not days; leaks happen
   - Step 1 (affected individuals) must happen BEFORE step 4 (broad announce)
   - For low-impact news, single broad-announce is fine
4. **Choose the right sender**
   - Org changes: CEO or function head
   - Policy: head of the function (HR for benefits, Security for security policy)
   - Hires: the hiring manager + the new hire's intro
   - Product launches (internal): product head + launch sponsor
   - The sender signals significance; getting it wrong undermines
5. **Write the announcement message**
   - Lead with the news (BLUF — what's changing)
   - Then the why
   - Then what it means for the audience
   - Then what's next (timeline, who to ask)
   - Tone: honest, direct, respectful; not corporate-speak
6. **Write the FAQ** — pre-empt what people will ask
   - Comp / benefits implications
   - Job / role implications
   - Timeline / transition
   - Decision rationale
   - Who decided
   - Who to ask
   - What's NOT changing (often as important as what is)
7. **Manager talking points** — give managers what they need
   - The same message, framed for one-on-one delivery
   - Anticipated employee questions + responses
   - What managers should NOT say (boundary)
   - When to escalate to HR / leadership
8. **Run pre-brief** — share with affected leaders 24–48h before broad announce
9. **Land the announcement** — on schedule; via the agreed channels
10. **Be present for follow-up** — sender available for Q&A; intranet post open for questions; named go-to
11. **Listen for adoption signals** — sentiment in the days after; surface misunderstandings; address openly

## Tone guidance by type

| Type | Tone |
|---|---|
| Product launch | Energized, specific, customer-focused |
| Org change | Clear, honest, respectful; minimal corporate-speak |
| Policy change | Direct, concrete; explain why |
| Exec hire | Warm welcome; what they'll own; how they came to this |
| Exec departure | Respectful; what changed; who covers in interim |
| Layoffs | Honest, accountable, specific; never minimize |
| M&A | Strategic rationale; what changes / doesn't; timing; what employees should/shouldn't do |
| RTO / hybrid | Direct, concrete; logistics; acknowledge mixed reception |
| Compensation / benefits | Clear; specific dates; opt-in/opt-out paths |

## Output contract

```json
{
  "announcement_id": "ANN-2026-014",
  "headline": "Welcoming Jordan Kim as our new VP Engineering",
  "type": "exec_hire",
  "timing": "2026-06-01T09:00 PT (Mon)",
  "sender": "CEO",
  "audience": "All employees",
  "sequencing": [
    {"step": 1, "audience": "Eng leadership team", "method": "1:1 calls", "by": "2026-05-30"},
    {"step": 2, "audience": "All managers", "method": "Email + manager Slack", "by": "2026-05-31T17:00"},
    {"step": 3, "audience": "All employees", "method": "All-hands email + Slack #announcements", "by": "2026-06-01T09:00"}
  ],
  "artifacts": {
    "all_hands_email": "...",
    "faq": [
      {"q": "What happens to the interim VP Eng arrangement?", "a": "..."},
      {"q": "Will there be reorganizations under Jordan?", "a": "No reorgs planned; Jordan will spend first 90 days listening"}
    ],
    "manager_talking_points": "...",
    "slack_post": "..."
  },
  "press": {"in_scope": true, "drafted_via": "write-press-release"},
  "follow_up_plan": "Q&A on Day 1 at all-hands; meet-the-team office hours weekly through Day 30",
  "warnings": ["Do not pre-announce externally; coordinate with PR for embargoed press"]
}
```

## Edge cases & failure modes

- **Leak risk** — high-impact news + many people pre-briefed = leak; minimize circle, sequence tightly
- **Sensitive content (layoffs, demotions)** — affected individuals informed first, by manager not email; legal-reviewed messaging
- **Time-zone-distributed company** — pick a moment that works for most; offer recording / read-after for others; avoid "announce Friday evening US time" for non-US employees
- **Multilingual** — translate key messages; FAQ in multiple languages
- **External-facing internal news** — coordinate carefully; embargo discipline
- **Departure announcements** — never speculate on cause; respectful framing
- **Reorgs** — anticipate the "what about my role" question; have answers ready before announce
- **M&A** — closing risk: do not pre-announce; legal + IR control
- **Polish vs honesty** — over-polished announcements feel inauthentic; concrete language wins
- **Manager preparedness** — under-prepped managers undermine the announcement; pre-brief is non-negotiable
- **Channel mismatch** — some news doesn't belong in Slack; pick gravity-appropriate channels
- **No follow-up** — announce → silence breeds distrust; commit to follow-up cadence

## Disclaimers

- For sensitive announcements (HR, M&A, layoffs, security incidents) coordinate with HR / Legal / Comms
- Internal announcements may become external — assume any internal message can leak
- Localized labor law may require specific notification procedures (works councils, severance, WARN Act)

## Related skills

- [[write-email]] — for the email artifact
- [[write-press-release]] — for external counterpart
- [[communicate-crisis]] — for incident announcements
- [[communicate-stakeholder]] — for tailored messages to specific audiences
- [[plan-rollout]] — for the change behind the announcement
- [[write-memo]] — for the leadership pre-brief
