---
name: rollout_planner
description: Phased rollout plans for change initiatives — product launches, system migrations, policy changes, reorgs, M&A integration, regulation adoption. Designs waves, pilots, comms cadence, success metrics, kill criteria, and rollback. Use when change has many users/systems to land and the risk of big-bang is unacceptable.
---

# plan-rollout

Design a phased rollout when a change affects many users, systems, or geographies and big-bang would be too risky. Output covers pilot design, wave sequencing, success gates, comms, monitoring, kill criteria, and rollback.

## When to use

Invoke this skill when:
- A new product feature needs gradual exposure (% of users, dark launch → GA)
- A system migration needs to land across many teams / regions
- A policy or process change needs adoption across an org
- A new compliance framework needs implementation
- A reorg / M&A integration needs sequenced execution
- An infrastructure change needs blue/green or canary

## Inputs

- **change** (required): what's being rolled out
- **scope** (required): users / systems / geographies affected (and their counts)
- **risk_profile** (optional): high / medium / low — affects pilot size and wave pace
- **dependencies** (optional): things that must precede rollout
- **kill_criteria** (optional): conditions that would trigger pause
- **timeline** (optional): deadline if any
- **stakeholders** (required): owners, sponsors, affected teams
- **output_format** (optional): `markdown` (default), `xlsx`, `presentation_outline`, `json`

## Standard structure

1. **Rollout charter** — what, why, success metrics, owner, deadline
2. **Pilot design** — first cohort + success criteria + exit conditions
3. **Wave plan** — cohort sequencing, sizes, gaps, exit gates per wave
4. **Comms cadence** — pre-wave, during, post-wave; per audience
5. **Training & enablement** — who needs what, when, format
6. **Support model** — how affected users get help during transition
7. **Monitoring** — what's measured in real time
8. **Kill / pause criteria** — explicit thresholds for halt
9. **Rollback plan** — if abort, how to revert
10. **Adoption metrics** — % rolled out, % adopted, leading indicators
11. **Risk register**
12. **Governance** — daily/weekly cadence; decision rights for go/no-go

## Rollout patterns

| Pattern | When to use |
|---|---|
| Canary (1% → 5% → 25% → 100%) | Product feature, infra change, when blast radius is large |
| Blue/green | Infra cut-over, easy rollback |
| Dark launch (shipping disabled) | Validate code paths under real traffic before enabling |
| Geographic waves (Region A → B → C) | Geo-specific compliance / risk; time zone friendly |
| Functional waves (one team / function at a time) | Org change, training-heavy |
| Customer-segment waves (internal → friendly customers → all) | Customer-facing changes |
| Cohort A/B (treatment / control) | Need to measure impact |
| Big-bang | Last resort — when phasing isn't possible or risk is low |

## Workflow

1. **Define success up front**
   - Outcome metric (what improves), adoption metric (% on new state), quality metric (errors, complaints, SLA)
   - Define what "success" looks like before pilot starts

2. **Design the pilot to maximize learning, not minimize risk**
   - Pilot must be diverse enough to surface issues that matter at scale
   - Right size: small enough to recover, large enough to be representative
   - Pilot exit criteria: explicit (e.g. "no P0 issues, NPS ≥ baseline, training completion >80%")

3. **Sequence waves**
   - Order by: low-risk-first OR low-volume-first OR friendly cohort first OR all of these
   - Gap between waves: time to detect issues and remediate (typically 1–4 weeks)
   - Wave size growth: each wave 2–5x prior, capped

4. **Comms per wave**
   - Pre-announce (T-2 weeks): "Here's what's coming, when, why, how to prepare"
   - Wave-open (T-0): "You're now in scope; here's how to use it / get help"
   - Mid-wave nudge: gentle reminders / training pointers
   - Wave-close: "What's next; thank you; here's where we go from here"
   - Channels: email + chat + intranet + manager cascade for big changes

5. **Training & enablement**
   - Identify who needs what — power users, regular users, support, admin
   - Format: self-serve docs, video, live workshop, office hours, embedded help
   - Pre-wave training; office hours during wave

6. **Support staffing**
   - Anticipate volume spike at each wave; staff support accordingly
   - Named go-to person per wave / region
   - Escalation path for issues that block adoption

7. **Monitoring dashboard**
   - Live: errors, performance, adoption %, support tickets
   - Daily during waves; weekly between
   - Compare against pre-rollout baseline

8. **Kill criteria** (mandatory)
   - Specific thresholds: error rate, customer escalations, SLA, security findings
   - Pre-agreed; written down; reviewed at each go/no-go gate
   - One person authorized to call kill / pause

9. **Rollback plan** (mandatory)
   - For each wave: how to revert; expected time; user impact during revert
   - Test rollback in pilot before any later wave

10. **Decision gates between waves**
    - Go / no-go meeting; criteria from step 2
    - Documented decision; sponsor signs off

11. **Post-rollout closeout**
    - Decommission old state (often missed; ghost systems linger for years)
    - Adoption review at 30/60/90 days
    - Retrospective; document lessons

## Output contract

```json
{
  "rollout": {"name": "Migrate to new identity provider", "owner": "...", "deadline": "2026-12-31"},
  "scope": {"users": 4800, "teams": 42, "regions": ["NA", "EU", "APAC"]},
  "success_metrics": [
    {"name": "Migration completion", "target": "100% of users on new IdP", "by": "2026-12-31"},
    {"name": "Support tickets/wave", "target": "<25 per 1000 users", "monitoring": "live"},
    {"name": "SLA breach", "target": "0 P0 incidents"}
  ],
  "pattern": "geographic_waves",
  "pilot": {
    "cohort": "Internal IT team (~80 users)",
    "start": "2026-08-15",
    "duration_weeks": 2,
    "exit_criteria": ["No P0/P1 issues open >24h", "Training completion ≥90%", "Support tickets <5 per 1000 users"]
  },
  "waves": [
    {"wave": 1, "name": "EMEA non-prod teams", "size": 200, "start": "2026-09-15", "duration_weeks": 2},
    {"wave": 2, "name": "EMEA all", "size": 1100, "start": "2026-10-01", "duration_weeks": 3},
    {"wave": 3, "name": "APAC all", "size": 800, "start": "2026-10-29", "duration_weeks": 3},
    {"wave": 4, "name": "NA tranche 1", "size": 1300, "start": "2026-11-19", "duration_weeks": 3},
    {"wave": 5, "name": "NA tranche 2 + remaining", "size": 1400, "start": "2026-12-10", "duration_weeks": 3}
  ],
  "kill_criteria": [
    "P0 security finding",
    "Authentication failure rate >2%",
    ">10 customer escalations within a wave",
    "Compliance officer issues halt directive"
  ],
  "rollback": {
    "method": "Revert IdP routing at gateway; keep old IdP active for 30 days post-cutover",
    "expected_duration": "<2 hours per wave",
    "tested_in_pilot": true
  },
  "comms_cadence": [
    {"audience": "All affected users", "schedule": "T-14d announce; T-2d remind; T-0 activation; T+7d close"},
    {"audience": "Managers cascade", "schedule": "T-21d brief"}
  ],
  "training": [
    {"audience": "End users", "format": "10-min self-serve video + FAQ", "by": "before T-14d"},
    {"audience": "Admins / IT", "format": "live workshop + runbook", "by": "before pilot"}
  ],
  "support": {"staffing_uplift_pct": 50, "office_hours_during_wave": "Daily 10-11 local"},
  "monitoring_dashboards": ["IdP health", "Auth success rate", "Ticket volume", "Adoption %"],
  "governance": {"daily_during_wave": "Standup 15min", "go_no_go_between_waves": "Friday EOD"},
  "decommission_plan": "Old IdP read-only at T+30d post-final-wave; fully off at T+90d"
}
```

## Edge cases & failure modes

- **Deadline-driven (compliance)** — rollout must finish by a date; calibrate wave sizes accordingly; still pilot
- **Mandatory adoption** — change everyone must accept (e.g. SSO); support staffing critical
- **Optional adoption** — adoption metric matters more than rollout %; design incentives
- **Reversal cost asymmetry** — when rollback is expensive (data migration, identity), pilot must be extra rigorous
- **Long-tail stragglers** — 90% rolled out in a month, last 10% takes another quarter; plan for that
- **Multi-vendor / multi-system dependency** — sequence carefully; coordinate cut-overs
- **Customer-facing** — comms must be customer-grade; legal/compliance review of external messages
- **Global** — multi-language comms, time-zone-friendly office hours, regional holidays
- **M&A integration** — culture and identity considerations beyond systems
- **Reorg adoption** — people changes are slower than tech changes; double the comms
- **Compliance deadline interaction** — line up rollout vs regulator timeline; legal in the loop
- **No kill criteria** — refuse to plan; ill-disciplined rollouts cause incidents
- **No rollback** — for irreversible changes, demand extra pilot scrutiny

## Disclaimers

- Phased rollouts trade speed for safety; pace is a deliberate choice
- Kill criteria are useless if unenforced; sponsor must commit to honoring them
- Decommission planning is half the rollout — don't skip it

## Related skills

- [[plan-project]] — for the broader project the rollout fits within
- [[decide-risk]] — for risk scoring per wave
- [[communicate-announcement]] — for the per-wave announcements
- [[communicate-stakeholder]] — for tailored messages to leadership
- [[write-memo]] — for sponsor go/no-go memos at gates
