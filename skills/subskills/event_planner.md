---
name: event_planner
description: Event runbooks with vendor coordination — conferences, summits, customer events, internal kickoffs, offsites, webinars. Produces full runbook (timeline, ownership, vendors, run-of-show, contingencies) and pre/during/post-event checklists. Use 4–12 weeks before for in-person; 2–6 weeks for virtual.
---

# plan-event

Generate a complete event plan: pre-event timeline, run-of-show, vendor coordination, attendee experience, contingencies, and post-event closeout. Scales from a 30-person internal offsite to a 1000-person customer summit.

## When to use

Invoke this skill when:
- An in-person event (conference, summit, customer day, internal kickoff, offsite) needs end-to-end planning
- A virtual / hybrid event needs runbook
- A webinar series needs structure
- An existing event needs a tighter runbook (last year felt chaotic)

## Inputs

- **event_type** (required): `conference`, `customer_summit`, `internal_kickoff`, `team_offsite`, `dinner`, `webinar`, `roadshow`, `awards`, `launch`
- **audience** (required): who (size, segments, exec/IC mix, geographic)
- **objective** (required): outcome (lead generation, community, alignment, celebration, education, deal acceleration)
- **date_and_venue** (optional or to-be-determined)
- **format** (required): `in_person`, `virtual`, `hybrid`
- **budget** (optional): hard cap, soft target
- **prior_event_postmortems** (optional): lessons from last time
- **output_format** (optional): `markdown` (default), `xlsx` (project plan), `notion`, `json`

## Standard structure

1. **Event charter** — objective, audience, success metrics, sponsor, budget cap
2. **Theme & narrative** — what attendees should feel/learn/decide
3. **Date & venue** — primary + backup; logistics constraints
4. **Run-of-show** — minute-by-minute agenda
5. **Speakers / hosts / talent** — invite, confirm, brief, dry-run
6. **Vendor stack** — venue, AV, catering, photography, swag, hotel block, ground transport, on-site staff, registration platform
7. **Attendee experience** — invitations, registration, pre-event, on-site, post-event
8. **Content & assets** — decks, signage, badges, swag, scripts, recordings
9. **Logistics** — load-in, dietary, accessibility, security, parking
10. **Comms plan** — pre-event marketing, day-of comms, post-event follow-up
11. **Risk register & contingencies** — speaker drops out, AV fails, weather, low attendance
12. **Budget tracker** — by category, with contingency buffer
13. **Day-of runbook** — checklists per role per hour
14. **Post-event** — feedback survey, follow-up sequences, leads handoff, debrief, retro
15. **Success measurement** — vs. defined success metrics

## Timeline (in-person event)

| Time before | Tasks |
|---|---|
| 12 weeks | Charter; venue contracted; save-the-date |
| 8 weeks | Theme + agenda v1; speakers invited |
| 6 weeks | Speakers confirmed; vendor contracts signed; registration open |
| 4 weeks | Final agenda; speaker dry-runs; comms cadence live |
| 2 weeks | Run-of-show locked; signage in production; load-in plan |
| 1 week | Final headcount to caterer; rehearsal; risk pass |
| Day before | Walk-through; AV test; staff brief |
| Day of | Runbook execution |
| Day after | Thank-you comms; survey out |
| 1 week after | Debrief / retro; recordings + materials posted |
| 4 weeks after | Lead-handoff complete; pipeline impact measured |

## Run-of-show template

```
TIME    OWNER     SEGMENT                     NOTES
08:00   Crew      Doors open / check-in       Coffee + light breakfast
09:00   Host      Welcome                     5 min; ground rules
09:05   CEO       Keynote                     Q&A at 09:25 (mic runners ready)
09:35   -         Coffee break               15 min; sponsor table active
09:50   Customer  Customer keynote            Pre-recorded backup ready
10:20   Multi     Panel                       4 panelists + moderator
11:00   -         Lunch                       Dietary stations
12:00   3 tracks  Breakouts                   Rooms A/B/C; runners staffed
13:30   Host      Closing remarks             Save-the-date for next year
14:00   Crew      Tear-down                   Recordings to AV by 17:00
```

## Vendor checklist

- **Venue** — contract, COI, deposit, walkthrough, load-in/load-out, AV provided/byo, WiFi, security
- **AV** — mics (lav, handheld, table), cameras, recording, streaming (hybrid), confidence monitors, backup
- **Catering** — breakfast / lunch / breaks / dinner; dietary; service style; final count deadline; gratuity
- **Photography / videography** — shot list, b-roll, deliverables, usage rights
- **Hotel block** — room rate, cutoff date, room types, attrition clause
- **Ground transport** — airport shuttle, local rides, late-night options
- **Registration** — platform, badge printing, on-site check-in, name spelling, dietary capture
- **Signage** — directional, branded, sponsor placement
- **Swag** — production lead time, customs (international), distribution
- **Security** — venue, ID checks, restricted-area policy
- **Insurance** — event insurance, COI exchange

## Workflow

1. **Pin objective + success metrics** — without these, you optimize for vibes
2. **Right-size scope to budget + timeline** — over-ambitious events fail visibly
3. **Build the runbook** working backwards from event day
4. **Vendor sprint** — contract critical-path vendors first (venue, AV, hotel)
5. **Talent management** — speakers need outsized care (briefs, travel, slides, dry-runs)
6. **Comms cadence** — save-the-date → invite → confirm → reminder → day-of → thanks → recordings
7. **Risk register** — every event has 3–5 things likely to go wrong; pre-plan response
8. **Rehearsal** — full or partial; mandatory for high-stakes
9. **Day-of staffing** — name a per-zone owner; one runbook per role
10. **Closeout** — survey within 24h; leads handed off; recordings posted; retro within 2 weeks; financial reconciliation

## Risk register (typical)

| Risk | Mitigation |
|---|---|
| Keynote speaker cancels | Pre-recorded backup; understudy briefed |
| AV failure | Vendor backup gear; non-AV backup plan (printed materials, smaller room) |
| Weather (outdoor) | Indoor backup; comms protocol |
| Low attendance | Last-week push; tighten room to look full |
| Over-attendance | Waitlist; overflow room with stream |
| Food poisoning | Vendor reputation + COI; medical staff aware |
| Security incident | Venue-coordinated plan; staff briefed |
| Hybrid tech failure | Two streams; redundancy; in-person not interrupted |

## Output contract

```json
{
  "event": {"name": "Acme Summit 2026", "type": "customer_summit", "format": "in_person", "date": "2026-09-15", "venue": "Pier 27, SF"},
  "objective": "Accelerate enterprise expansion pipeline; deepen customer community",
  "success_metrics": [{"metric": "Pipeline influenced", "target_usd": 5000000}],
  "audience": {"size": 350, "mix": "60% customers, 25% prospects, 15% partners"},
  "budget_usd": {"total_cap": 420000, "by_category": {...}},
  "timeline": [...],
  "run_of_show": [...],
  "vendors": [
    {"category": "AV", "vendor": "...", "contract_status": "signed", "deposit_paid": true}
  ],
  "speakers": [
    {"name": "CEO", "session": "Keynote", "confirmed": true, "dry_run_date": "2026-09-12"}
  ],
  "comms_cadence": [...],
  "risks": [...],
  "day_of_runbook": [
    {"role": "Registration lead", "checklist": [...]}
  ],
  "post_event": {"survey_deadline": "2026-09-16", "retro": "2026-09-29", "recordings_posted_by": "2026-09-22"}
}
```

## Edge cases & failure modes

- **Compressed timeline** — under 6 weeks for in-person is risky; offer a virtual alternative
- **International** — visas, customs (swag), tax (registration in some countries), local holidays
- **Accessibility** — ASL, captions, dietary, mobility — confirm early
- **Hybrid done badly** — remote feels second-class; design for both audiences explicitly
- **VIP attendee management** — separate workflow (host, escort, comms)
- **Recording rights / consent** — capture explicit consent; honor opt-outs
- **Photography consent** — signage; opt-out badges
- **Force majeure** — contract clauses; cancellation insurance
- **Vendor coordination meetings** — weekly 30min from T-8 weeks onward
- **Single point of failure (one person carrying everything)** — backup ownership on critical roles
- **Sponsor / partner expectations** — written agreements; deliverable checklist

## Disclaimers

- Events have many failure modes; redundancy is cheap insurance
- Budget contingency typical 10–20%; some surprises always happen
- Post-event measurement is half the value; don't skip

## Related skills

- [[plan-project]] — when the event is part of a broader program
- [[plan-meeting]] — for individual sessions within the event
- [[communicate-announcement]] — for invitations and reminders
- [[write-email]] — for speaker invites, attendee comms
- [[write-presentation]] — for keynote decks
- [[plan-travel]] — for traveling speakers / VIPs
