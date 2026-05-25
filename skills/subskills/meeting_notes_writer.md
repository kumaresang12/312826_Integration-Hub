---
name: meeting_notes_writer
description: Generate structured meeting notes from transcripts, recordings, or live notes — decisions, action items, discussion summary, attribution, and follow-ups. Use when the user provides a transcript (or has [[read-audio]]/[[read-video]] produce one) and wants notes suitable for sharing with attendees and absentees.
---

# write-meeting-notes

Convert raw meeting content (transcript, audio, video, or sparse human notes) into shareable structured notes. Notes should be readable by someone who wasn't there, and should never lose decisions or action items.

## When to use

Invoke this skill when:
- The user provides a meeting transcript, recording, or rough notes
- A standup / sync / one-on-one / steering committee needs a written record
- Multiple stakeholders need a consistent recap
- Audit / compliance contexts require minute-style documentation

## Inputs

- **source** (required): transcript text, audio/video file, or sparse human notes; route media through [[read-audio]] / [[read-video]] first
- **meeting_type** (optional): `standup`, `sync`, `1on1`, `team_meeting`, `steering`, `board`, `customer_call`, `interview`, `kickoff`, `retro`, `all_hands`
- **attendees** (optional): list of names + roles (helps speaker mapping)
- **date_time_tz** (optional)
- **purpose / agenda** (optional)
- **style** (optional): `lightweight` (default), `minutes` (formal board-style), `action_focused`, `narrative`
- **audience** (optional): attendees vs absentees vs leadership — affects detail
- **output_format** (optional): `markdown` (default), `docx`, `pdf`, `json`

## Standard structure

```
# <Meeting title>

**Date:** YYYY-MM-DD HH:MM TZ
**Duration:** N minutes
**Attendees:** A (role), B (role), C (role)
**Apologies:** D (role)
**Facilitator:** A
**Notetaker:** <name or "auto-generated">

## TL;DR
<3–5 bullets that an absentee needs>

## Decisions
- <Decision 1 — owner, effective date if applicable>
- <Decision 2>

## Action items
| # | Action | Owner | Due | Status |
|---|---|---|---|---|
| 1 | ... | A | YYYY-MM-DD | Open |

## Discussion summary
### <Topic 1>
- Context / problem
- Key points raised (attributed where useful)
- Outcome (decision / parked / next step)

### <Topic 2>
...

## Open questions / parked items
- <Question — owner to resolve, by when>

## Next meeting
- Date, agenda preview

## Appendix
- Links shared in chat
- Documents referenced
- Full transcript (if attached)
```

Style variants:
- **Standup**: skip discussion summary; structure as per-person updates + blockers + asks
- **Minutes (board/steering)**: number every decision; record motions, movers, seconders, vote counts; verbatim resolutions
- **Customer call**: emphasize customer asks, commitments made, follow-ups
- **Interview**: skills observed, signals (positive/negative), recommendation, follow-up questions
- **Retro**: went well / didn't / try next; per-item votes; experiments to run
- **1on1**: usually private; topics, agreements, blockers, growth items

## Workflow

1. **Confirm scope and audience**
   - Are notes for attendees only, the broader team, or external (customer, regulator)?
   - Confidentiality — anything off the record?

2. **Ingest the source**
   - For audio/video: route through [[read-audio]] or [[read-video]] with diarization on
   - For chat transcripts: preserve speaker turns
   - For sparse human notes: ask user to confirm gaps before inventing

3. **Map speakers**
   - If transcript has Speaker A/B/C, ask user (or infer from attendee list + content) to relabel with names
   - Once mapped, replace consistently throughout

4. **Extract structure (decisions, actions, questions)**
   - Decision markers: "we'll do X", "decided", "approved", "going with"
   - Action markers: "I'll", "you'll", "we should", "by Friday"
   - For each action, capture: owner (one person, not a team), task (verb-first), due date (absolute, not "next week")
   - Open questions: anything ending in "?" left unresolved, or explicitly parked

5. **Cluster by topic**
   - Meetings rarely follow the agenda linearly; group conversation chunks by topic
   - Preserve a rough chronological order within and across topics

6. **Write the discussion summary**
   - For each topic: context (1 line) → key points (3–5 bullets) → outcome (decision / next step / parked)
   - Attribute when the speaker matters ("Bob proposed X"); skip attribution when the idea is what matters
   - Use indirect speech ("Alice said the deadline is at risk") not verbatim quotes — UNLESS the wording matters (commitment, escalation, quotable)

7. **Write the TL;DR last**
   - Pull the 3–5 highest-signal items from decisions + actions + key outcomes
   - Test: an absentee reading only the TL;DR knows what they missed

8. **Sanity checks**
   - Every action has one owner and a date
   - No anonymous "they should…" actions
   - Names spelled consistently
   - Dates are absolute, with year if ambiguous
   - Confidential threads handled per source's expectations
   - Don't paraphrase commitments — preserve exact wording where it's contractual

9. **Distribute hint**
   - Suggest recipients (attendees + relevant absentees + action owners)
   - Suggest subject line if delivered by email (chain to [[write-email]])

## Anti-patterns

- **Verbatim transcription as "notes"** — that's a transcript, not notes; compress
- **Topic dumps without outcomes** — every topic should end with decision / next step / parked status
- **Group action items** ("the team will…") — assign to one person
- **Vague deadlines** ("soon", "next week") — pin to a date
- **Editorializing** — don't insert opinions the meeting didn't reach
- **Dropping disagreement** — when participants disagreed, record the positions, not just the eventual winner
- **Losing the parking lot** — items deferred must still appear under Open Questions

## Output contract

```json
{
  "title": "...",
  "date_time": "2026-05-21T10:00:00-07:00",
  "duration_min": 45,
  "attendees": [{"name": "Alice", "role": "..."}],
  "apologies": [],
  "tldr": ["..."],
  "decisions": [{"text": "...", "effective": "..."}],
  "action_items": [{"id": 1, "task": "...", "owner": "Alice", "due": "2026-05-30", "status": "open"}],
  "topics": [
    {"title": "Vendor choice", "context": "...", "points": ["..."], "outcome": "Decided: Vendor X"}
  ],
  "open_questions": [{"text": "...", "owner": "..."}],
  "next_meeting": {"date": "...", "agenda_preview": "..."},
  "transcript_link": "...",
  "confidentiality": "Internal"
}
```

## Edge cases & failure modes

- **Multiple speakers talking at once** — diarization may merge or split incorrectly; surface uncertainty; flag to user
- **Off-the-record segments** — exclude entirely; note "<segment off the record>" if context demands
- **Customer / vendor on the call** — never include internal-only sidebars; consider two versions (internal + customer-facing)
- **Sensitive personnel matters (1on1, hiring debrief)** — restrict distribution; default to private
- **No transcript, only sparse notes** — ask user to fill specific gaps; do NOT invent decisions or quotes
- **Meeting that ran long / off-topic** — summarize topically, not chronologically; flag if no decisions reached
- **Recurring meetings** — link to prior notes; note what changed since last
- **Multi-language meetings** — produce notes in primary language; offer translated TL;DR if requested
- **Live edits during meeting** — version the notes; preserve the "as-shared" version

## Related skills

- [[read-audio]] / [[read-video]] — to produce the transcript these notes draw from
- [[write-summary]] — when the user just wants a TL;DR, not full notes
- [[write-email]] — to send the notes out
- [[write-memo]] — when a meeting outcome needs to become a decision memo for non-attendees
