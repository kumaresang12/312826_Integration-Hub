---
name: crisis_communicator
description: Crisis comms drafts — outages, breaches, safety incidents, data exposure, legal events, reputational crises, executive misconduct. Produces holding statements, internal comms, customer/regulator notifications, media statements, and follow-up cadence. Use when something has gone wrong and the org must communicate under pressure. Coordinates with legal, comms, security.
---

# communicate-crisis

Generate crisis-comms artifacts under time pressure: holding statements, internal and external notifications, regulator filings, media talking points, and follow-up cadence. Designed to protect honesty, trust, and legal posture simultaneously. Crisis comms is a team sport — this skill drafts; legal / comms / leadership decide.

## When to use

Invoke this skill when:
- An outage / incident affects customers or operations
- A security breach or data exposure has been confirmed or suspected
- A safety incident has occurred
- A regulator inquiry or enforcement action lands
- A leadership / employee misconduct event surfaces
- A controversial public event puts the org under scrutiny
- Media inquiry / negative story is incoming

## Inputs

- **incident_type** (required): outage / breach / safety / legal / personnel / reputational / regulatory
- **what_we_know** (required): confirmed facts only
- **what_we_dont_know** (required): explicit uncertainty
- **what_we_are_doing** (required): immediate response
- **stakeholders_affected** (required): who needs to know what
- **legal_constraints** (required): privilege, regulatory reporting obligations, ongoing investigation
- **timeline_pressure** (required): how soon comms must go out (regulatory deadlines, media cycle)
- **prior_messaging** (optional): if comms have already gone out
- **output_format**: package — holding statement, internal note, customer notification, regulator filing draft, press statement, social, FAQ, executive talking points

## Crisis comms principles

1. **Speed + accuracy beats either alone** — empty speed is denial; perfect accuracy delayed is silence
2. **Acknowledge before explaining** — say something happened before saying what or why
3. **Honest uncertainty > false certainty** — saying "we don't yet know" is credible
4. **No speculation about cause** until investigation supports it
5. **No minimization** — don't downplay; people see through it
6. **One voice** — designate a spokesperson; route inbound through them
7. **Update on a cadence** — even "no new information" beats silence
8. **Apologize when warranted, not reflexively** — appropriate accountability builds trust; performative apology erodes
9. **Action-oriented** — what we're doing now > how we feel
10. **Customer/affected-party-first** — they hear directly from us, not via press

## Standard artifact package

1. **Holding statement** (T+0 to T+1 hour) — first public-ready statement
2. **Internal pre-brief** — what employees / leaders need to know NOT to speculate publicly
3. **Customer notification** — direct to affected customers
4. **Regulator notifications** — per jurisdictional requirements
5. **Media statement** — for press inquiries
6. **Social channel posts** — coordinated wording
7. **Executive talking points** — for leadership conversations
8. **FAQ (internal)** — for customer-facing teams
9. **Follow-up cadence plan** — when to update next, in what venue
10. **Post-resolution comms plan** — closing message, retrospective, commitments

## Holding statement template

```
[Date · Time TZ]

We are aware of [issue describing observed impact in user-relevant terms]. We are investigating.

[What we know / what is observed — minimal, factual]
[What we don't yet know — explicit]
[What we are doing right now]

[How and when we will update]

We apologize for the impact this is having on [audience]. We will share more as soon as we have it.

Contact: [single named point of contact]
```

## Workflow

1. **Convene the response team**
   - Incident lead (technical / operational)
   - Legal
   - Comms / PR
   - Security (if breach)
   - HR (if personnel)
   - Customer-facing function head
   - Executive sponsor
   - Designated spokesperson

2. **Establish facts before language**
   - What is observed (impact)
   - What is confirmed (cause / scope, if known)
   - What is suspected
   - What is unknown
   - Timeline of events

3. **Apply legal & regulatory check**
   - Reporting obligations (GDPR 72h, HIPAA 60d, SEC 4-day for material incidents under 8-K, sector-specific)
   - Privilege considerations
   - Ongoing investigation constraints
   - Insurance notification obligations

4. **Draft the holding statement first**
   - Use template above
   - Approve through legal + comms + sponsor before issuing

5. **Affected-party direct notification**
   - Specific to who's affected
   - What happened that affects them
   - What they should do
   - What we're doing
   - How to reach us
   - Resources (credit monitoring for breach; refund/credit for SLA; etc.)

6. **Regulator notification**
   - Use the framework's prescribed format
   - Submit through official channel
   - Preserve copy for record

7. **Press statement**
   - Same facts as holding; expand only as confirmed
   - On the record / off the record / on background — clarify with reporter
   - Don't speculate; don't engage in litigation by press release

8. **Internal alignment**
   - Pre-brief leaders before broader announce so they don't speculate
   - Brief customer-facing teams; arm them with the FAQ
   - Instruct: do not speculate publicly; do not share details outside approved channels

9. **Cadence updates**
   - Set expectations: "next update in X hours"
   - Stick to cadence even if no new info ("we continue to investigate; no new facts")
   - Material developments → faster update

10. **Resolution announcement**
    - When stabilized: confirm restoration / containment / resolution
    - Reaffirm what we're committed to (often: post-mortem, follow-up actions)

11. **Post-incident comms**
    - Public post-mortem (where appropriate)
    - Letter to affected parties
    - Commitment to remediation; what changes so it doesn't recur
    - Regulator follow-up

## Tone calibration by incident type

| Type | Tone |
|---|---|
| Outage | Accountable, technical-when-useful, customer-impact-first, fix-focused |
| Breach | Cautious factually, customer-protective, transparent on scope as confirmed, action-oriented |
| Safety | Empathetic to affected, accountable, no speculation on cause until investigated |
| Legal / litigation | Minimal public statement; defer to filings; "we don't comment on pending litigation" is acceptable |
| Personnel / misconduct | Respectful of process and individuals; protective of investigation integrity |
| Regulatory action | Factual, deferential, full cooperation framing |
| Reputational (controversy) | Honest, accountable; address the substance, not the perception |

## Output contract

```json
{
  "incident_id": "INC-2026-031",
  "type": "breach",
  "phase": "T+90min",
  "team_assembled": ["IC", "Legal", "Comms", "Security", "CISO", "GC", "CEO"],
  "facts": {
    "confirmed": ["Unauthorized access to subset of customer data observed 2026-05-22 08:14 UTC", "Access contained at 09:02 UTC"],
    "unknown": ["Scope of affected customers (under analysis)", "Whether data exfiltrated"]
  },
  "regulatory_obligations": ["GDPR 72h notification — clock started 08:14 UTC; due 2026-05-25 08:14 UTC", "CCPA — assess; potential 30-day customer notice"],
  "spokesperson": "CISO",
  "holding_statement": "...",
  "customer_notification_draft": "...",
  "regulator_notification_draft": "...",
  "press_statement": "...",
  "internal_prebrief": "...",
  "executive_talking_points": "...",
  "social_posts": [{"channel": "X", "text": "..."}, {"channel": "LinkedIn", "text": "..."}],
  "faq": [...],
  "cadence_plan": [
    {"when": "T+4h", "venue": "Status page update + customer email if scope known"},
    {"when": "T+12h", "venue": "Status page update; regulator pre-notification call"},
    {"when": "T+24h", "venue": "Customer notification; broader public update"}
  ],
  "do_not_say": ["'Sophisticated' (don't characterize)", "'Limited' before scope confirmed", "Anything about specific threat actor without attribution-grade evidence"],
  "post_incident_commitments": ["Public post-mortem within 14 days", "Affected-customer support line for 30 days", "Independent security review with findings published"]
}
```

## Edge cases & failure modes

- **Speed pressure** — fight the urge to publish before facts; better a holding statement than a wrong one
- **Internal vs external timing** — affected employees / customers should hear before press; coordinate
- **Conflicting facts during investigation** — say what's confirmed; don't repeat unconfirmed claims even to deny them (the denial spreads the claim)
- **Litigation risk** — every external statement may be evidence; legal review non-negotiable for material incidents
- **Privilege protection** — investigation findings may be privileged; communication strategy should preserve, not waive
- **Insurance** — policies often require timely notification; check first 24h
- **Multi-jurisdiction** — different regulators have different deadlines and content requirements
- **Media speculation while you're silent** — fill the vacuum with brief honest statements; silence is a strategy that often fails
- **Executive media training gaps** — coach the spokesperson; do not put untrained people in front of press
- **Social pressure** — outrage on social is fast; respond with calm, factual updates; don't engage with bad-faith actors
- **Apologizing in legal grey-zone** — work with counsel on language ("we regret" / "we apologize for the impact" / "we are sorry this happened"); legal implications vary
- **Internal leak risk** — restrict pre-brief circle; expect leaks for high-impact events; have plan
- **Personnel matters** — never identify individuals in public comms; HR / legal process
- **Foreign-language affected parties** — translate; do not rely on machine translation for legal notifications

## Disclaimers

- Crisis comms must be legal + comms + leadership-approved before release; this skill drafts
- Regulatory notifications have specific format and content requirements per jurisdiction
- For material incidents at public companies, securities-law disclosure rules apply
- This is not legal advice

## Related skills

- [[write-email]] — for individual customer / regulator outreach
- [[write-press-release]] — for the resolution press release (not the initial holding)
- [[communicate-announcement]] — for non-crisis internal announcements
- [[communicate-stakeholder]] — to tailor by audience
- [[analyze-policy]] — to check regulatory notification obligations
- [[plan-meeting]] — to set up the response-team standups
