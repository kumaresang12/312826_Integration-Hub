---
name: stakeholder_communicator
description: Stakeholder-specific communications — tailored messages for each audience around a change, decision, project, or event. Produces a stakeholder map + per-stakeholder message (medium, framing, key asks). Use when one piece of news has very different implications and emotional landings across audiences.
---

# communicate-stakeholder

Take a single piece of news / decision / change and produce tailored communications for each audience based on what they care about, what they should do, and how the change affects them. Different from [[communicate-announcement]] (one message to many): this skill produces a different version per stakeholder group.

## When to use

Invoke this skill when:
- A change has materially different implications for different stakeholders (customers, employees, partners, investors, regulators)
- A project milestone needs different framings for sponsors vs team vs affected users
- A decision needs to be communicated to people who supported it and people who didn't
- A program needs ongoing tailored comms across stakeholder groups
- A leader needs to brief multiple senior audiences with the same underlying material

## Inputs

- **core_message** (required): the underlying news or decision
- **stakeholders** (required): list of audiences with characteristics
- **objective_per_stakeholder** (required): what each should think / do
- **constraints**: timing, embargo, channel availability
- **tone_guidance** (optional): per-stakeholder
- **output_format** (optional): `package` (default — one set per stakeholder), individual artifacts

## Stakeholder mapping

For each stakeholder, capture:

1. **Identity** — name / role / group
2. **Interest** — what they care about regarding this topic
3. **Influence** — high / med / low — how much their reaction matters
4. **Current position** — supportive / neutral / skeptical / opposed
5. **What they need to know** — facts directly relevant
6. **What they need to do** — action, decision, support
7. **What they fear** — concerns to address head-on
8. **Channel** — email, 1:1, all-hands, written brief, presentation
9. **Cadence** — one-off, ongoing
10. **Owner** — who delivers the message
11. **Sequencing** — when in the cascade

## Standard structure per stakeholder

```
TO: <Stakeholder>
FROM: <Owner>
CHANNEL: <medium>
WHEN: <timing>

WHAT'S HAPPENING (their angle)
- ...

WHY IT MATTERS TO YOU
- ...

WHAT WE'RE ASKING
- ...

WHAT WE'RE COMMITTING
- ...

QUESTIONS YOU MAY HAVE
- ...
```

## Workflow

1. **Identify all stakeholders** — internal + external; primary + secondary
2. **Score interest × influence** (2×2)
   - High interest + high influence: manage closely (priority comms)
   - High interest + low influence: keep informed
   - Low interest + high influence: keep satisfied (light, targeted)
   - Low interest + low influence: monitor
3. **Per stakeholder, design the message**
   - Start from THEIR concerns, not yours
   - Lead with what matters to them
   - Address fears explicitly, not by avoidance
   - Specific asks tied to their role
4. **Pick the right medium**
   - High-influence / high-stakes: 1:1 conversation first; written follow-up
   - Skeptical: more time + dialogue, less broadcast
   - Supportive: lighter touch; brief in advance for their amplification
   - Mass audiences: efficient (email + intranet); offer Q&A path
5. **Choose the right messenger**
   - Sponsor of the news for high-influence stakeholders
   - Functional leader for function-specific impact
   - HR for people implications
   - Trusted neutral for skeptical groups
6. **Sequence carefully**
   - High-influence skeptics first (give them time to digest before broadcast)
   - Then affected operational groups
   - Then broad
   - External last (or coordinated with internal embargo)
7. **Anticipate reactions**
   - For each stakeholder: positive / neutral / negative reaction scenarios
   - Prepared responses for common objections
8. **Listening loop**
   - After each conversation, capture: concerns raised, requests, sentiment
   - Adapt subsequent comms accordingly
   - Don't broadcast a uniform message if early conversations reveal big concerns
9. **Coordinate sender consistency**
   - Different audiences may hear different framings but same facts
   - Never contradict; never selectively omit material facts
10. **Document and track** — stakeholder log: messages sent, reactions, follow-ups owed

## Common stakeholder lenses

| Stakeholder | Cares about | Tone |
|---|---|---|
| Executive sponsor | Strategy, ROI, risk | Brief, BLUF, asks |
| Skeptical exec | Specifics, evidence, what could go wrong | Direct, prepared, dialogic |
| Working team | Impact on their work, schedule, support | Concrete, accountable, asks for input |
| Affected individuals | Personal impact (job, comp, location) | Personal, respectful, specific |
| Customer | Their service, their data, their commitments | Customer-grade, factual, options |
| Partner | Joint dependencies, contracts, joint comms | Collaborative, aligned, clear ask |
| Investor / board | Strategy, financial impact, governance | Strategic, evidence-based, candid |
| Regulator | Compliance posture, controls, transparency | Factual, deferential, complete |
| Press / public | Story, fairness, accuracy | On the record, controlled, accurate |
| Union / works council | Worker impact, process, consultation rights | Process-aware, factual, willing to consult |

## Output contract

```json
{
  "core_message": "Migrating customer support from Tool A to Tool B over Q3",
  "stakeholder_map": [
    {"name": "CSO (sponsor)", "interest": "Strategy + outcomes", "influence": "high", "position": "supportive"},
    {"name": "Support managers", "interest": "Team impact + ramp", "influence": "high", "position": "concerned"},
    {"name": "Support reps", "interest": "Daily workflow", "influence": "med", "position": "anxious"},
    {"name": "Engineering", "interest": "Integration burden", "influence": "med", "position": "neutral"},
    {"name": "Customers", "interest": "No service disruption", "influence": "high", "position": "unaware"},
    {"name": "Vendor (Tool B)", "interest": "Successful onboarding", "influence": "med", "position": "supportive"}
  ],
  "messages": [
    {
      "stakeholder": "Support managers",
      "channel": "30-min 1:1 + written brief",
      "owner": "Director of Support",
      "when": "Week of 2026-06-01",
      "key_points": [
        "Why we're moving",
        "Phased rollout — your team will be Wave 2 starting Aug 15",
        "Training plan + capacity buffer during transition",
        "What we're asking: identify two power users for early access"
      ],
      "anticipated_concerns": [
        "Productivity dip during transition → mitigation: lighter ticket targets for 3 weeks",
        "Manager workload during change → mitigation: change champions identified"
      ]
    },
    {
      "stakeholder": "Customers",
      "channel": "Email + status page banner",
      "owner": "Head of CX",
      "when": "T-14 days from their wave",
      "key_points": [
        "We're upgrading support tools to serve you better",
        "No action needed",
        "What you'll notice — minor UI changes; ticket history preserved"
      ]
    }
  ],
  "sequencing": [
    {"step": 1, "audience": "Sponsor + support managers", "when": "T-8 weeks"},
    {"step": 2, "audience": "Support reps", "when": "T-6 weeks"},
    {"step": 3, "audience": "Engineering integration leads", "when": "T-5 weeks"},
    {"step": 4, "audience": "Customers in wave", "when": "T-2 weeks per wave"}
  ],
  "listening_loop": "Weekly stakeholder check-ins during transition",
  "consistency_check": "All messages share core facts; tone and emphasis vary"
}
```

## Edge cases & failure modes

- **Skeptical stakeholder ignored** — they'll surface concerns later when they have more power; engage early
- **Customer messaging conflicting with internal** — never; coordinate
- **Selective omission** — telling stakeholder A something material that stakeholder B doesn't hear: usually leaks and destroys trust
- **Wrong messenger** — a junior delivering high-stakes news to senior audience reads wrong; pair appropriately
- **Tone-policing** — over-soften and lose meaning; concrete language wins over diplomacy when stakes are real
- **Cross-cultural stakeholder** — formality, directness, hierarchy norms vary; calibrate
- **Regulator audience** — strict factual basis; avoid characterization; legal review
- **Union / works council** — consultation rights and procedures vary by jurisdiction; legal/HR partnership required
- **Press inquiry triggered by leak** — chain to [[communicate-crisis]]
- **Stakeholder ghosting** — followup explicitly; their silence isn't agreement
- **Pre-existing tensions** — pre-existing relationship issues color message reception; account for them
- **Power asymmetry** — when one stakeholder can force outcomes, design comms accordingly without sacrificing honesty

## Disclaimers

- Tailored messaging must remain consistent on facts; tailoring is framing, not fabrication
- For external / regulatory / labor-law-sensitive comms, partner with legal/comms/HR
- Listening is half the work; build in the loop

## Related skills

- [[communicate-announcement]] — when message is broadly the same
- [[communicate-status]] — for ongoing project updates
- [[communicate-crisis]] — when stakes / urgency are very high
- [[write-email]] / [[write-memo]] / [[write-presentation]] — to draft individual artifacts
- [[plan-rollout]] — when stakeholder comms accompany a phased change
