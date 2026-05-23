---
name: meeting_planner
description: Meeting agendas with timing, prep materials, attendee guidance, and explicit outcomes. Use to design meetings that produce decisions — from quick standups to multi-day offsites. Generates pre-reads, agenda flow, role assignments, and recap template.
---

# plan-meeting

Design meetings that produce outcomes — decisions, alignment, learning — instead of consuming time. Output covers everything from purpose and prep through to post-meeting recap shape.

## When to use

Invoke this skill when:
- A meeting is being scheduled and the organizer wants it to actually accomplish something
- A recurring meeting needs a redesign because it's not productive
- A multi-day offsite needs an agenda
- A workshop / strategy session needs structure
- A high-stakes meeting (board, executive review, customer escalation) needs prep

## Inputs

- **purpose** (required): the outcome the meeting must produce (decision, alignment, brainstorm, status, kickoff, retro, learning)
- **duration** (required): time budget
- **attendees** (required): names + roles + decision rights
- **meeting_type** (optional): `standup`, `1on1`, `team`, `cross_functional`, `steering`, `board`, `customer`, `workshop`, `offsite`, `retro`
- **prior_context** (optional): linked docs, prior meeting recap
- **constraints**: time zone, hybrid (in-person + remote), language
- **output_format** (optional): `markdown` (default), `calendar_invite`, `json`

## Standard structure

```
Meeting: <Title>
Purpose: <single sentence — the outcome>
Duration: 60 min · Date: ... · TZ: ...
Attendees: <name (role; required/optional; decision-maker?)>
Facilitator: <name>
Notetaker: <name>
Pre-read deadline: <date>

Pre-reads (≤ X pages, sent 24h before):
- <doc 1>
- <doc 2>

Agenda
1. (5m) Opening — purpose restate, decisions needed, ground rules
2. (15m) Context — recap of what's changed since last touch
3. (20m) <Topic 1> — desired outcome stated up front
4. (15m) <Topic 2>
5. (5m) Close — decisions captured, action items confirmed, next-meeting check

Decisions needed today:
- <Decision 1>
- <Decision 2>

Out of scope today (parking lot):
- <Topic A>

Logistics: link / room / dial-in / interpreter / accessibility
```

## Workflow

1. **Sharpen the purpose** — if it's not a sentence, the meeting isn't ready to plan
   - "Decide X by end of meeting" is good; "Discuss X" is not (push to "decide" or "produce Y artifact")

2. **Confirm the meeting should happen**
   - Is this a meeting or an email/doc?
   - Decisions of <1 owner with input from <3 people = async
   - Genuine debate / alignment / sensitive discussion = meet

3. **Right-size attendees**
   - Decision-makers (must)
   - Subject experts (must)
   - Stakeholders (decide: required or async-update)
   - Optional: never invite "just in case"

4. **Design agenda outside-in**
   - Open with outcome statement + agenda preview
   - Most important / hardest topic first (energy is highest)
   - Build in time for the topic that always runs over
   - Reserve 5–10% for close + actions

5. **Pre-reads**
   - For decision meetings, attach a 1–3 page pre-read with the question, options, and recommendation
   - Send 24h ahead (longer for execs)
   - State "pre-read required — meeting will start at the decision, not the background"

6. **Time-box ruthlessly**
   - Per agenda item: stated duration + outcome
   - Hard time-boxing for brainstorms; softer for genuine debate
   - Facilitator's job is to hold time

7. **Assign roles**
   - **Facilitator** — drives agenda, time, equity of voice (not necessarily the senior person)
   - **Notetaker** — captures decisions and actions; uses [[write-meeting-notes]] after
   - **Decision-maker** — the A in RACI for any decision on the agenda
   - **Devil's advocate** (for big decisions) — explicit role to challenge

8. **Pre-empt anti-patterns**
   - One person dominates: facilitator round-robins; uses async written input first
   - Decisions deferred: pre-commit "we will decide X today"
   - Off-agenda drift: parking lot
   - Late joiners derailing: catch them async after

9. **Hybrid / remote-friendly design**
   - Default to camera-on for engagement
   - Remote attendees get equal facilitation attention
   - Pre-read + structured agenda matters more in hybrid
   - For multi-TZ, rotate inconvenient times across the group

10. **Close right**
    - Restate decisions made (verbal confirmation)
    - Confirm action items with owners and dates
    - "Did we accomplish the purpose?" — explicit check
    - Set up the post-meeting recap (who, when, distribution)

## Meeting-type variants

| Type | Defaults |
|---|---|
| Standup | ≤15min, daily, per-person update + blockers, no debate |
| 1on1 | 25–45min, weekly/biweekly, employee-driven agenda |
| Team weekly | 30–60min, decisions + roundtable, async pre-read |
| Cross-functional | 45–60min, single decision focus, multiple stakeholders |
| Steering committee | 60–90min, monthly, status + decisions + risks |
| Board | 90–180min, formal minutes, formal materials package |
| Customer escalation | 30–45min, sharp agenda, post-call follow-up commitment |
| Workshop | 2–4hr, breakouts, artifact output |
| Offsite | 1–3 days, mix strategic + social, breakout structure |
| Retrospective | 60–90min, what worked / didn't / try, time-boxed |

## Output contract

```json
{
  "title": "...",
  "purpose": "Decide which CDP vendor to advance to contract",
  "duration_min": 60,
  "datetime": "2026-06-03T14:00-04:00",
  "attendees": [
    {"name": "Alice", "role": "CTO", "required": true, "decision_maker": true},
    {"name": "Bob", "role": "Head of Data", "required": true},
    {"name": "Carol", "role": "Security", "required": true}
  ],
  "facilitator": "Bob",
  "notetaker": "Project PM",
  "pre_reads": [
    {"title": "Vendor comparison v2", "url": "...", "max_pages": 3, "deadline": "2026-06-02T17:00"}
  ],
  "agenda": [
    {"order": 1, "duration_min": 5, "topic": "Open — decision needed, ground rules"},
    {"order": 2, "duration_min": 10, "topic": "Material changes since last review (Q&A only)"},
    {"order": 3, "duration_min": 35, "topic": "Decision: Vendor X vs Y vs Z", "outcome": "Selected vendor + open negotiation items"},
    {"order": 4, "duration_min": 10, "topic": "Close — decision recap, actions, next step"}
  ],
  "decisions_needed": ["Selected vendor", "Negotiation lead", "Decision date for contract execution"],
  "parking_lot": ["Long-term consolidation strategy across data platform"],
  "logistics": {"hybrid": true, "video_link": "...", "room": "..."},
  "post_meeting": {"recap_owner": "PM", "recap_deadline": "2026-06-03T18:00", "distribution": [...]}
}
```

## Edge cases & failure modes

- **No real purpose** — refuse; suggest async alternative
- **Wrong people in the room** — surface; suggest re-invite list
- **Senior person derailing** — facilitator must hold the agenda; use parking lot
- **Time-zone unfriendly recurring meetings** — propose rotation
- **Calendar tetris** — pre-reads + recap let absentees stay informed without attending
- **Confidential / restricted** — confirm distribution; check NDA/clearance
- **Customer-facing escalation** — narrow attendee list internally; pre-brief before customer call
- **Board meeting** — formal minutes; legal/compliance bound; templated structure
- **Workshop with breakouts** — pre-assign breakout groups; pre-stage materials
- **All-hands / large meetings** — agenda + Q&A queue + recording for absent

## Disclaimers

- Plans don't run themselves — facilitation is half the value
- A good meeting beats a long meeting; ruthlessly time-box

## Related skills

- [[write-meeting-notes]] — for the post-meeting recap
- [[analyze-meeting]] — to assess past meetings for redesign
- [[write-memo]] — for pre-read material for decision meetings
- [[communicate-stakeholder]] — for invite framing for sensitive meetings
- [[plan-event]] — for larger gatherings
