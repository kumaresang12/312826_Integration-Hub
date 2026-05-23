---
name: meeting_analyzer
description: Pull decisions, action items, risks, open questions, and dynamics from meeting content (transcripts, recordings, sparse notes). Different from [[write-meeting-notes]] (which produces a recap) — this skill extracts analytical signal across one meeting or a series, including commitment tracking, risk surfacing, and engagement patterns.
---

# analyze-meeting

Analyze meeting content as data: extract decisions and their owners, action items with deadlines, risks raised vs. dismissed, open questions, dependencies, and (when relevant) participation patterns. Works on one meeting OR a series of related meetings (e.g. weekly steering, project standups, customer calls over a quarter).

## When to use

Invoke this skill when:
- A leader needs to extract decisions and actions from a transcript, not just produce notes
- A program / project manager needs to track commitments across a series of meetings
- Customer success needs to pull commitments / risks from customer calls
- Investigations / post-mortems need a structured timeline from raw recordings
- Compliance needs a defensible record of decisions and dissenting views
- A series of meetings needs cross-cut analysis: recurring risks, dropped items, missed deadlines

For a recap document, use [[write-meeting-notes]] (this skill's output often feeds into that).

## Inputs

- **source** (required): transcript text, recording (route via [[read-audio]] / [[read-video]]), or sparse human notes
- **mode** (optional): `decisions_and_actions` (default), `risks`, `commitments_tracker`, `dynamics`, `timeline`, `series_analysis`, `full`
- **attendees** (optional): names + roles
- **prior_meetings** (optional): for series analysis — links to earlier transcripts / extracted commitments
- **agenda** (optional): topics expected
- **followups_to_track** (optional): list of prior action items to check status on
- **sensitivity** (optional): `internal`, `customer_facing`, `legal_privileged`
- **output_format** (optional): `markdown` (default), `json`, `xlsx` (good for commitment tracker)

## Extraction targets

1. **Decisions**
   - Decision text (verbatim or close)
   - Who decided (single owner / consensus / explicit voter list)
   - Effective date / when in force
   - Dissenting views (when expressed)
   - What was decided AGAINST (the rejected alternative — often as important)

2. **Action items**
   - Specific task (verb-first)
   - Owner (single person — never a team)
   - Due date (absolute)
   - Status: new / continued / completed / blocked
   - Linked to which decision or topic

3. **Risks raised**
   - Risk statement
   - Raised by whom
   - Acknowledged / dismissed / parked / escalated
   - Owner if assigned
   - Linked mitigation

4. **Open questions**
   - Question
   - Who owns getting the answer
   - By when

5. **Dependencies**
   - "We need X from Team Y" — capture both sides
   - Blocked-on entries
   - Cross-team coordination requirements

6. **Commitments to external parties**
   - Promises made to customers, partners, regulators
   - Critical for legal record-keeping
   - Verbatim quote + speaker + timestamp

7. **Disagreements & their resolution**
   - Where the room split
   - Whether resolved by decision, deferred, or unresolved

8. **Sentiment shifts / energy**
   - Where the conversation turned (skepticism → alignment, alignment → concern)
   - Useful for understanding stakeholder positions

9. **Off-agenda topics**
   - What wasn't on the agenda but consumed time
   - May indicate larger unaddressed issues

10. **Participation patterns (mode=`dynamics`)**
    - Talk-time per person (approximate, from diarization)
    - Voices not heard
    - Interruption patterns
    - Use cautiously; not for performance evaluation

11. **Commitment tracking (mode=`commitments_tracker`)** — across a series
    - Every action item from prior meetings: completed / continued / dropped / re-committed
    - Slipped deadlines
    - Recurring "we'll get to this next time" patterns
    - Reliability score per owner (low ceremony — for self-awareness, not blame)

## Workflow

1. **Ingest**
   - Recording → [[read-audio]] (with diarization) or [[read-video]] (with audio + slide OCR for screen-shares)
   - Resolve speaker labels to names (use attendee list)
   - Preserve timestamps — they're the audit trail

2. **Build a topical structure**
   - Group transcript segments by topic, not chronology
   - Each topic block: context → discussion → resolution (decision / action / parked)

3. **Extract decisions**
   - Markers: "we'll go with", "decided", "approved", "let's", "agreed", "the call is", "for the record"
   - Verify: did the meeting actually conclude, or did consensus appear and then dissolve?
   - For controversial decisions, capture: who proposed, who supported, who dissented, what concerns were noted

4. **Extract action items**
   - Markers: "I'll", "you'll", "we should", "let me", "by Friday", "next week", "before the next meeting"
   - Convert relative dates to absolute (use meeting date + day-of-week mention)
   - Reject vague "someone should" — flag for clarification rather than assigning to no one
   - Owners must be named individuals; "the team will" → flag

5. **Risk extraction**
   - Markers: "concern", "worried", "risk", "downside", "what if", "fragile", "depends on"
   - Distinguish: raised-and-mitigated vs raised-and-dismissed vs raised-and-parked
   - Risks dismissed without mitigation are often the most important to surface

6. **Commitments to externals (when customer / partner / regulator call)**
   - Extract verbatim language of any promise made
   - Capture: what was promised, by whom (which side), implied or explicit deadline, conditionals
   - These are legally/contractually significant — flag for legal/account-team review if sensitive

7. **Series analysis (mode=`series_analysis` or `commitments_tracker`)**
   - For each prior commitment, search current meeting for status updates
   - Mark: completed (with evidence) / continued / dropped (and why if discussed) / silently dropped (no update)
   - Surface "silently dropped" items prominently — these are where projects go to die
   - Track recurring topics (mentioned 3+ times across the series with no resolution)
   - Identify owners who consistently deliver vs. consistently slip

8. **Dynamics (mode=`dynamics`)**
   - Compute approximate talk-time per speaker from diarization timestamps
   - Identify voices that were notably quiet
   - Identify topics where one person dominated
   - Use language carefully — these are observations, not judgments; don't use for performance reviews
   - Suppress this mode if attendees are <4 (privacy / one-on-one context)

9. **Cross-checks**
   - Every action linked back to a transcript timestamp / quote
   - Every decision attributable to specific moment
   - Dissenting views preserved even if the decision went the other way
   - Conditional commitments flagged ("if X then we'll do Y")

10. **Outputs**
    - Single meeting: decisions list, actions list, risks list, open questions, headline takeaway
    - Series: commitments tracker + recurring patterns + trend line on delivery
    - For sensitive contexts (customer commitments, board): pair with [[write-meeting-notes]] for distribution

## Output contract

```json
{
  "meeting": {"title": "Q3 Steering Review", "date": "2026-05-21", "duration_min": 75, "attendees": [{"name": "Alice", "role": "VP Eng"}]},
  "decisions": [
    {
      "id": "D-2026-05-21-01",
      "text": "Approve $400K Phase 1 funding for billing migration",
      "owner": "CFO",
      "support": ["CEO", "VP Eng"],
      "dissent": [{"person": "VP Finance", "reason": "Prefers deferring to Q4 for budget reasons"}],
      "effective": "Immediate",
      "transcript_ref": "[00:42:18]"
    }
  ],
  "action_items": [
    {
      "id": "A-2026-05-21-01",
      "task": "Submit detailed Phase 1 plan to steering committee",
      "owner": "Alice (VP Eng)",
      "due": "2026-05-30",
      "linked_decision": "D-2026-05-21-01",
      "transcript_ref": "[00:44:02]"
    }
  ],
  "risks_raised": [
    {
      "risk": "Vendor X has not yet demonstrated EU data residency",
      "raised_by": "Compliance Lead",
      "resolution": "parked",
      "owner": "Compliance Lead to confirm by 2026-06-15",
      "transcript_ref": "[00:51:30]"
    }
  ],
  "external_commitments": [],
  "open_questions": [
    {"question": "Should the Phase 1 scope include the legacy reconciliation tool?", "owner": "Alice", "due": "Next steering"}
  ],
  "off_agenda_time": [{"topic": "Hiring freeze impact", "minutes": 12, "outcome": "carried to ELT meeting"}],
  "headline": "Phase 1 funding approved with EU residency caveat; one VP dissented; 4 actions assigned",
  "series_analysis": {
    "applies_to": ["2026-05-07", "2026-05-14", "2026-05-21"],
    "completed_prior_actions": 7,
    "continued": 3,
    "silently_dropped": 2,
    "recurring_unresolved_topics": [{"topic": "Customer reporting limitations", "appearances": 4}]
  },
  "warnings": ["Speaker C unidentified in 8% of transcript; some attributions inferred"],
  "sensitivity": "internal"
}
```

## Edge cases & failure modes

- **Sparse or noisy transcript** — flag confidence; do not invent decisions
- **Multiple speakers talking over each other** — diarization will merge; decisions made in those moments need careful verification
- **Customer or external party on the call** — sensitive commitments need legal/account-team review before circulating
- **"We agreed to think about it" non-decisions** — flag as parked, not as decisions
- **One person dominating** — capture for the user's awareness; don't use as judgment
- **Off-the-record / "this doesn't leave the room" segments** — exclude entirely; note their existence only if material
- **Legal privilege** — meetings with counsel may be privileged; mark and restrict distribution
- **Customer escalation calls** — capture commitments precisely; even hedged language ("we'll look into it") matters
- **Board meetings** — formal minutes have legal requirements (motions, seconders, votes); chain to [[write-meeting-notes]] mode=`minutes`
- **Performance / personnel discussions** — restrict access; do not analyze for dynamics
- **Series across long time spans** — naming, scope, and people change; preserve continuity by linking commitments to durable IDs
- **Action items without owners or dates** — flag rather than guess; common failure mode of meetings
- **Recordings missing for some sessions in a series** — analyze what you have; note gaps

## Disclaimers

- Generated extraction; verify before relying for legal or contractual purposes
- Commitments to external parties should be reviewed by account team / legal
- Participation analysis is for self-awareness, not evaluation
- Sensitive content (legal, HR, customer) requires appropriate routing

## Related skills

- [[read-audio]] / [[read-video]] — to produce the transcript this skill analyzes
- [[write-meeting-notes]] — for the shareable recap document
- [[analyze-feedback]] — for customer-call themes across many calls
- [[write-memo]] — when a decision needs to be documented to broader audience
- [[write-email]] — to send action item assignments
