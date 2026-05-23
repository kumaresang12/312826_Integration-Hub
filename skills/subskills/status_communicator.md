---
name: status_communicator
description: Status updates to leadership — project, program, function, or business unit. Produces concise, BLUF-style updates with metrics vs plan, achievements, risks, asks, and next steps. Use for weekly leadership digests, monthly business reviews, quarterly board updates, or one-off escalation updates.
---

# communicate-status

Write status updates that respect the reader's time and produce action. Status comms fail in two directions: too much detail (no one reads) or too little signal (no one acts). This skill calibrates to audience and cadence.

## When to use

Invoke this skill when:
- A regular status update needs writing (weekly / monthly / quarterly)
- A program or initiative needs a leadership update at a milestone
- An escalation needs a status report
- A board / steering committee needs a written update before / instead of a meeting

For meeting recaps use [[write-meeting-notes]]; for crisis comms use [[communicate-crisis]].

## Inputs

- **scope** (required): what's being reported (project, function, business unit, program)
- **audience** (required): exec / sponsor / board / cross-functional / team
- **cadence** (required): one-off / weekly / monthly / quarterly
- **period** (required): the dates covered
- **goals_or_okrs** (optional): what the reporting unit is targeting
- **metrics** (optional): the numbers that matter
- **prior_update** (optional): for "what changed" framing
- **output_format** (optional): `markdown` (default), `slack`, `email`, `pdf`, `slide`

## Standard structure

```
STATUS · <scope> · <period> · <RAG status>

TL;DR (3 lines — what happened, what's the status, what's needed)

PROGRESS VS PLAN
- <metric/milestone>: <actual vs target> <trend>
- ...

WINS
- <accomplishment, dated, attributable where useful>

RISKS / ISSUES
- <risk>: <owner>, <due / mitigation>, <severity>

DECISIONS NEEDED / ASKS
- <ask>: <who can resolve>, <by when>

NEXT PERIOD
- <focus areas / commitments>

DEEP DIVE (optional, for those who want detail)
- ...
```

## RAG status conventions

- **Green** — on plan; no leadership attention needed
- **Amber** — at-risk; specific ask or visibility needed
- **Red** — off plan; immediate escalation / decision needed

Don't go red just for attention; don't stay green to avoid escalation. RAG should be honest.

## Workflow

1. **Confirm audience + cadence** — exec audience reads only TL;DR; sponsor reads sections; team reads detail
2. **Lead with status** — RAG at the top with one-sentence rationale
3. **TL;DR in 3 lines** — what happened, status, what's needed
4. **Show progress against plan** — metrics vs targets, milestones vs schedule, with trend
5. **Highlight wins concretely** — quantify; attribute; cite what changed
6. **Honest risks**
   - Distinguish risks (potential) from issues (actual)
   - Per item: owner, severity, mitigation, status
   - Don't list 20 risks; list 3–5 that matter at this audience level
7. **Asks that are unmissable**
   - Decisions, resource asks, escalations, unblocks
   - Bold and specific; who / what / by when
8. **Next period commitments** — not vague directions; specific deliverables
9. **No buried lede** — if there's an escalation, lead with it; don't hide in section 4
10. **Tone calibration**
    - Exec: terse, BLUF, numbers
    - Sponsor: business + execution
    - Team: more context, more detail
    - Board: strategic + risk-aware

## Anti-patterns

- **All green, all the time** — credibility-destroying; one honest red is more valuable
- **Process narrative** ("This week we held 3 meetings…") — outputs > activities
- **Hidden asks** — buried at the bottom or wrapped in passive voice
- **Same template every period** — not adapting to what's actually happening
- **Metric drift** — metric changed mid-quarter to look better; surface honestly
- **Hopium** ("on track if everything goes well") — surface dependencies; honest reds for things off track
- **Too long** — exec status >1 page is rarely read; tier the detail
- **No comparison to plan** — status without "vs target" is just activity
- **Wall of bullets** — group thematically; 3–5 bullets per section max

## Output contract

```json
{
  "scope": "Identity Migration Program",
  "period": {"start": "2026-05-15", "end": "2026-05-22"},
  "audience": "Sponsor (CIO)",
  "rag": "Amber",
  "rag_rationale": "Pilot delayed 1 week due to IdP vendor maintenance window; mitigations in place",
  "tldr": [
    "Pilot now starts 2026-08-22 (was 2026-08-15) due to vendor maintenance",
    "Recovered 5 days via parallelized integration testing",
    "Need decision on retiring SAML proxy by 2026-06-15 (Architecture Review)"
  ],
  "progress": [
    {"item": "Pilot users provisioned", "actual": 80, "target": 80, "status": "green"},
    {"item": "Integration coverage", "actual": "12/15 systems", "target": "15/15", "status": "amber"}
  ],
  "wins": [
    "Negotiated 12-month liability cap into MSA (Procurement + Legal)",
    "Built rollback automation; tested with synthetic users"
  ],
  "risks_and_issues": [
    {"type": "issue", "item": "Vendor maintenance window unannounced", "severity": "Medium", "owner": "Vendor Mgmt", "mitigation": "Working with vendor on advance notice protocol; embedded SLA clause in MSA"},
    {"type": "risk", "item": "Identity contention with HR system if reorgs ship same week", "severity": "Medium", "owner": "Identity Lead", "mitigation": "Schedule coordination with People Ops"}
  ],
  "asks": [
    {"ask": "Decision on retiring SAML proxy at Aug 22 pilot start", "owner": "Architecture Review board", "by": "2026-06-15"}
  ],
  "next_period": [
    "Finalize pilot user comms",
    "Complete integration tests for remaining 3 systems",
    "Architecture Review submission for SAML proxy decision"
  ],
  "deep_dive_link": "..."
}
```

## Edge cases & failure modes

- **Bad news after good news** — keep weekly cadence consistent; don't hide
- **Multi-audience updates** — write one for each; cross-pollination via summary
- **Numbers that disagree** with prior period — explain restatement
- **Sensitive (security, legal, HR) status** — restrict distribution; mark classification
- **Customer-affecting issues in status** — coordinate with customer-facing teams BEFORE landing in distributed update
- **Cross-team status** — don't characterize other teams' work for them; quote or attribute
- **PR-style status** that smooths over reality — push back; status' job is signal, not narrative
- **No prior update** — first status sets the baseline; be more thorough about context
- **Status fatigue** — when cadence is too frequent, audience tunes out; review with sponsor

## Disclaimers

- Status is signal, not advocacy
- Forward-looking statements ("we expect to ship X by Y") are best-effort; flag risk to those projections

## Related skills

- [[write-memo]] — for the deeper version when status crosses into decision-needed
- [[write-meeting-notes]] — for meeting-derived status
- [[write-presentation]] — for monthly business review decks
- [[communicate-stakeholder]] — for tailored messages to specific stakeholders
- [[communicate-crisis]] — when status crosses into incident territory
