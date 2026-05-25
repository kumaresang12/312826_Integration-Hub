---
name: onboarding_planner
description: New-hire onboarding plans — 30-60-90 day plan, week-1 schedule, learning curriculum, intro list, access provisioning, success metrics. Tailored to role, level, function, and team context. Use to give a new hire (or their manager) a clear ramp from day 1 to "fully ramped".
---

# plan-onboarding

Generate a structured onboarding plan for a new hire: pre-start, week 1, 30/60/90 day milestones, learning curriculum, intro list, access provisioning, and check-in cadence. Calibrated to role level (IC vs. manager vs. executive) and function.

## When to use

Invoke this skill when:
- A new hire is starting and the manager needs to plan onboarding
- A team needs a reusable onboarding template
- An exec is joining and a 100-day plan is expected
- Internal mobility (transfer/promotion) needs ramp planning
- An onboarding program is being designed for a new role family

## Inputs

- **role** (required): title + level + function
- **start_date** (required)
- **manager** (required) + **peer team** (optional)
- **role_brief** (optional): JD or success criteria (chain from [[write-job-description]])
- **company_context** (optional): stack, tools, key initiatives, recent context the new hire should know
- **buddy / mentor** (optional)
- **goals** (optional): explicit 30/60/90 day targets if set
- **format** (optional): `manager_plan`, `hire_plan` (employee-facing), `both`
- **output_format** (optional): `markdown` (default), `docx`, `notion`, `json`

## Standard structure

### Pre-start (T-2 to T-0 weeks)
- Offer accepted ✓
- Equipment ordered (laptop, peripherals)
- Accounts provisioned (email, SSO, key systems)
- Welcome email + day-1 logistics
- Pre-reading: company onboarding doc, team charter, recent strategy memo
- Buddy assigned

### Week 1 (orientation)
- Day 1: welcome, equipment, accounts, intro to manager + team, lunch, light reading
- Days 2–5: company orientation (history, mission, customers, products), team intros, tooling setup, first small task
- End of week 1: 1:1 with manager — reflections, questions

### Weeks 2–4 (immersion)
- Deep dives: product, customers, tech stack, GTM motion, key playbooks
- Shadow customer calls / engineering rituals / sales motions / etc.
- Meet key stakeholders (intro list of 10–15 names)
- First independent contribution (small, low-risk, signal-rich)

### Days 30 (ramp checkpoint)
- **Goal**: understand the role; deliver first concrete output
- 1:1 with manager: review, calibrate, address blockers
- Self-assessment

### Days 60 (productive checkpoint)
- **Goal**: shipping independent work; embedded in team rituals
- Mid-cycle review with peers; collect feedback
- Adjust focus areas

### Days 90 (fully ramped)
- **Goal**: owns a meaningful piece of scope; can be evaluated on impact
- Full performance review
- Forward plan for next quarter

### Days 100 (for executives)
- Strategic readout: what they observed, where they're directing energy, asks of the org

## Role-specific patterns

| Role | Focus areas in onboarding |
|---|---|
| IC engineer | Tools, codebase tour, first PR week 1, on-call shadow, ramp PRD |
| IC product | Customer calls, metrics tour, competitive landscape, write first PRD by 30d |
| IC sales (AE) | Product cert, persona briefings, role-play, ride-alongs, first own deal by 60d |
| IC customer success | Account portfolio, playbooks, shadow QBRs, own first QBR by 60d |
| Manager (people) | Skip-levels with team, read prior reviews, observe 1on1s, refresh team charter |
| Senior manager / Director | Stakeholder map; vision alignment; quarterly OKRs; budget + headcount |
| VP / executive | 100-day plan; stakeholder listening tour; strategic write-up at day 90 |
| Customer-facing | Customer NDA training, escalation playbook, first solo call by 30d |
| Compliance / risk | Reg landscape briefing, audit history, control library tour |

## Workflow

1. **Confirm scope of plan** — manager-facing detailed plan, hire-facing motivational version, or both
2. **Lock pre-start logistics** — equipment + access is the #1 source of bad week-1 experience
3. **Design Week 1 minute-by-minute** — over-scheduled is better than under; new hires want structure
4. **Build the 30/60/90 with explicit goals** — measurable, dated, owner clear
5. **Curate the learning curriculum** — 5–10 must-read docs, 3–5 must-watch sessions, key recurring meetings to observe
6. **Build the intro list** — 10–15 people with reason ("Talk to X about Y because Z")
7. **Plan the first task** — small enough to ship in week 1; visible enough to build credibility
8. **Set check-in cadence** — daily week 1, then 2×/week through week 4, weekly thereafter
9. **Equip the manager** — give the manager 1on1 questions for weeks 1/4/8/12
10. **Equip the buddy** — clarify buddy role, time commitment, availability
11. **Surface known gotchas** — institutional context that's hard to discover ("we don't deploy on Fridays", "X is sensitive politically")
12. **Plan the success debrief at 90 days** — confirm fit, adjust focus, plan next quarter

## 30/60/90 template

```
30 DAYS — LEARN
Outcomes:
- Onboarded into all required systems and rituals
- Met all immediate team members + key stakeholders
- Completed required compliance / security training
- Delivered first small contribution (specify)
- Has a written perspective on top 3 priorities

60 DAYS — CONTRIBUTE
Outcomes:
- Shipping work autonomously
- Owns a defined slice of scope
- Has built trust with manager + peers
- Mid-cycle feedback collected

90 DAYS — IMPACT
Outcomes:
- Fully ramped — measured on standard team metrics
- Owns Q1 deliverables
- Manager + peer feedback positive
- Forward plan for next quarter
```

## Output contract

```json
{
  "hire": {"name": "...", "role": "Senior Backend Engineer", "level": "IC5", "start_date": "2026-06-15"},
  "manager": "...",
  "buddy": "...",
  "pre_start_checklist": [
    {"item": "Laptop ordered", "owner": "IT", "by": "2026-06-08", "status": "..."}
  ],
  "week_1_schedule": [
    {"day": "Mon", "items": [
      {"time": "09:00", "topic": "Welcome + equipment", "owner": "Manager"},
      {"time": "10:00", "topic": "HR orientation", "owner": "People Ops"}
    ]}
  ],
  "30_60_90": {
    "30": {"goals": [...], "deliverables": [...], "check_in_date": "2026-07-15"},
    "60": {"goals": [...]},
    "90": {"goals": [...]}
  },
  "learning_curriculum": [
    {"item": "Company mission deck", "format": "doc", "estimated_min": 30, "by_when": "Week 1"},
    {"item": "Product walkthrough recording", "format": "video", "estimated_min": 45, "by_when": "Week 1"}
  ],
  "intro_list": [
    {"name": "Carol (Head of Data)", "purpose": "Cross-functional dependencies on data pipeline; align on data-contract roadmap", "by_when": "Week 2"}
  ],
  "first_task": {"description": "Pair on bug in <area>; ship one PR", "deadline": "End of week 1"},
  "check_in_cadence": "Daily first week, 2x/week weeks 2-4, weekly thereafter",
  "manager_questions": {
    "week_1": ["What's working?", "What's confusing?", "What do you need that you don't have?"],
    "week_4": ["What's the team doing well? What could be better?", "Who has been most helpful?"],
    "week_8": ["What outcomes are you confident you can own next quarter?"]
  },
  "known_gotchas": ["Deploys frozen Fri afternoon", "Compliance training mandatory by day 30"]
}
```

## Edge cases & failure modes

- **Remote / hybrid hire** — first week without in-person is hard; over-invest in synchronous time
- **Time zone different from team** — explicit overlap-hour expectations
- **Internal transfer** — abbreviated company orientation but expanded function ramp
- **Executive joining** — 100-day plan, listening tour, board onboarding (if applicable)
- **Backfill of departed person with bad transition** — bridge gap with extra docs; named go-to
- **Brand-new function (no existing playbook)** — onboarding plan is more open; emphasize learning + writing-as-you-go
- **Cross-cultural** — surface communication norms early
- **Compliance / clearance-required roles** — clearance backlog can block; have interim work
- **Visa / immigration paperwork** — coordinate with mobility; can delay start
- **First-day mishaps** (no laptop, no access) — manager owns; have backup plan
- **Manager out for week 1** — assign a delegate; don't skip planned interactions

## Disclaimers

- Plans should be customized to the individual; templates are starting points
- Onboarding is two-way — the team learns from the hire too; capture observations
- 30/60/90 milestones are guides; some roles ramp faster or slower legitimately

## Related skills

- [[write-job-description]] — the source of role expectations
- [[plan-meeting]] — for 1on1s and team intros
- [[write-email]] — for welcome and intro emails
- [[communicate-announcement]] — for team-wide new-hire announcement
- [[train-content]] — for role-specific curriculum
