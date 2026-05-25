---
name: project_planner
description: Project plans with milestones, dependencies, risks, RACI, and resource needs. Produces a phase/workstream breakdown, schedule, critical path, risk register, and stakeholder map. Use for new initiatives, change programs, implementations, migrations, product launches.
---

# plan-project

Generate a complete project plan from a brief: scope, phases, milestones, dependencies, resources, risks, governance, and success metrics. Output is suitable for stakeholder sign-off and execution.

## When to use

Invoke this skill when:
- A new initiative needs a structured plan (migration, implementation, launch, transformation)
- A program needs phase planning before kickoff
- A bid is won and execution planning kicks in
- A reorg / change program needs a runway and milestones

## Inputs

- **objective** (required): the outcome being delivered
- **scope** (required): in / out / constraints
- **deadline** (optional): hard target date
- **budget** (optional): financial constraint
- **team** (optional): available roles + capacity
- **methodology** (optional): `waterfall`, `agile`, `hybrid` — affects phase shapes
- **prior_plans / similar_engagements** (optional): for calibration
- **risk_tolerance** (optional): high / medium / low
- **output_format** (optional): `markdown` (default), `xlsx` (Gantt-friendly), `mpp` (MS Project), `json`

## Standard structure

1. **Project charter** — objective, scope, success criteria, sponsor, deadline, budget
2. **Stakeholder map** — roles + interest + influence + engagement plan; RACI
3. **Phase / workstream breakdown** — typical 3–7 phases
4. **Milestones** — go/no-go gates; tied to specific dates
5. **Schedule** — task list with duration, dependencies, owner, start/end
6. **Critical path** — longest dependency chain; what controls the deadline
7. **Resource plan** — by role × time; flag conflicts
8. **Risk register** — top 8–12, with likelihood/impact/mitigation/owner
9. **Dependencies** — external + internal
10. **Communication plan** — cadence, audiences, formats
11. **Budget plan** — at phase / milestone level
12. **Change control** — process for scope changes
13. **Success metrics & acceptance** — measurable, dated
14. **Definition of done** per deliverable

## Phase patterns

| Type | Typical phases |
|---|---|
| Implementation | Discovery → Design → Build → Test → Cut-over → Hypercare |
| Migration | Assessment → Planning → Pilot → Wave 1..N → Decommission |
| Product launch | Define → Build → Beta → GA → Iterate |
| Change program | Diagnose → Design → Pilot → Scale → Embed |
| M&A integration | Day-1 → 100 days → Year-1 → Steady state |
| Compliance program | Gap analysis → Remediation → Validation → Audit |

## Workflow

1. **Clarify the charter** — one paragraph; if can't, plan is premature
2. **Work backwards from deadline** if there's a hard date; forwards if there isn't
3. **Decompose into phases**, then phases into workstreams, then workstreams into tasks (3–5 levels max)
4. **Estimate duration per task** — use historical analogs; for new work, range estimates (P50 / P90)
5. **Build the dependency graph** — what must finish before what starts (FS, FF, SS, SF)
6. **Identify the critical path** — the chain that determines the end date; protect aggressively
7. **Resource leveling** — same person doing 3 tasks at once is fiction; resolve conflicts
8. **Risk register** — top 8–12 with mitigations and owners
9. **Contingency** — explicit time and budget buffers (10–25% typical depending on uncertainty)
10. **Governance** — sponsor cadence, working-team cadence, decision rights
11. **Communication plan** — who hears what, how often, in what format
12. **Output the plan** — narrative + table view + Gantt-friendly export
13. **Pre-mortem** — "if this plan failed, what would the cause be?" — surface and pre-mitigate

## RACI

For each major deliverable / decision, one of each:
- **R** (Responsible) — does the work; can be multiple
- **A** (Accountable) — single owner; signs off
- **C** (Consulted) — input needed
- **I** (Informed) — kept aware

A common failure: too many A's. Exactly one A per item.

## Output contract

```json
{
  "charter": {"objective": "...", "scope_in": [...], "scope_out": [...], "success_criteria": [...], "sponsor": "...", "deadline": "2026-12-15", "budget_usd": 1500000},
  "phases": [
    {"name": "Discovery", "start": "2026-06-01", "end": "2026-07-15", "deliverables": ["Current-state assessment", "Target-state design"], "milestone_gate": "Phase 1 approval"}
  ],
  "workstreams": [
    {"name": "Data migration", "lead": "...", "phases": ["Discovery", "Build", "Cut-over"]}
  ],
  "milestones": [
    {"name": "Phase 1 approval", "date": "2026-07-15", "exit_criteria": ["Sponsor sign-off", "Budget release"], "go_no_go": true}
  ],
  "tasks": [
    {"id": "T-101", "name": "Inventory source systems", "phase": "Discovery", "duration_days": 10, "depends_on": [], "owner": "Data lead", "start": "2026-06-01", "end": "2026-06-12"}
  ],
  "critical_path": ["T-101", "T-104", "T-220", "T-410"],
  "resources": [{"role": "Data engineer", "fte": 2.0, "start": "2026-06-01", "end": "2026-11-30"}],
  "risks": [
    {"id": "R-1", "risk": "Source-system access delays", "likelihood": "M", "impact": "H", "mitigation": "Pre-stage access requests at kickoff", "owner": "PM"}
  ],
  "dependencies_external": ["Vendor X SI engagement", "Security review approval"],
  "raci": [{"deliverable": "Target-state design", "R": ["Data lead", "Architect"], "A": "Architect", "C": ["Security", "Compliance"], "I": ["Sponsor"]}],
  "governance": {"sponsor_cadence": "biweekly", "steering": "monthly", "working_team": "weekly"},
  "comms_plan": [{"audience": "Sponsor", "format": "1-page status", "cadence": "weekly Mon"}],
  "budget": {"phase_1": 200000, "phase_2": 700000, "phase_3": 500000, "contingency_pct": 0.15},
  "premortem_top_risks": ["Scope creep on Phase 2", "Hypercare under-resourced"],
  "definition_of_done": [...]
}
```

## Edge cases & failure modes

- **Unclear sponsor / no A** — push back; cannot plan without accountable owner
- **Hard deadline + uncertain scope** — surface explicitly; one must give
- **Estimate optimism** — historical analogs help; pad for unknowns
- **Resource availability assumed** — verify with people managers before committing
- **External dependencies treated as internal** — call out and assign someone to manage the external
- **Risk register that's too long** — top-down by likelihood × impact; 8–12 is usually right
- **Governance overhead** — too many meetings can starve doing; right-size
- **Change-control vs. agile** — agile plans iterate; embed a learning cadence
- **Multi-party plans (consortium, joint venture)** — name decision rights explicitly
- **Holiday / freeze periods** — bake into schedule (Dec, regional holidays, mobile freeze, etc.)
- **Compliance overlays** — security review, legal review, data protection review — add explicit gates
- **Hypercare under-planned** — most projects skip this; budget 1–4 weeks of intensive support post-launch

## Disclaimers

- Plans should be living documents; re-baseline at phase boundaries
- Estimates have inherent uncertainty; range > point
- Risk register requires active management, not just authoring

## Related skills

- [[plan-rollout]] — for phased rollouts within a project
- [[decide-risk]] — for the risk-register backing
- [[write-memo]] — for sponsor briefings on plan status
- [[communicate-status]] — for ongoing status communications
- [[plan-meeting]] — for governance meeting design
