---
name: ticket_creator
description: Open tickets in Jira / ServiceNow / Linear / Asana / GitHub Issues / Zendesk — with appropriate fields, labels, assignees, priority, links. Use to spawn follow-up work from any other skill (e.g. analysis findings → tickets, meeting actions → tickets). Handles bulk creation with templating.
---

# create-ticket

Operational skill that creates tickets / issues in work-tracking systems. Different from drafting the ticket content (which the calling skill produces) — this skill handles the create API, field mapping, validation, and confirmation.

## When to use

Invoke this skill when:
- Action items from a meeting need to become tracked tickets ([[write-meeting-notes]] / [[analyze-meeting]] → create-ticket)
- Bugs or gaps from analysis need entry into the bug tracker
- Compliance findings need remediation tickets ([[audit-compliance]] / [[audit-pii]] → tickets)
- Vendor proposal conditions need to become tracked work
- A user requests ticket creation directly

This is an action skill — confirm before creating; bulk creates can produce noise.

## Inputs

- **system** (required): `jira`, `servicenow`, `linear`, `asana`, `github`, `gitlab`, `zendesk`, `freshdesk`
- **project / board** (required): destination
- **issue_type** (required): bug / task / story / epic / incident / request — system-specific
- **summary** (required): one-line title
- **description** (required): body (markdown / wiki / system-specific)
- **assignee** (optional): username or email
- **reporter** (optional, default = current user)
- **priority** (optional)
- **labels / components / tags** (optional)
- **due_date** (optional)
- **parent / epic_link** (optional)
- **custom_fields** (optional): system-specific
- **attachments** (optional)
- **links / related_issues** (optional)
- **dry_run** (default true on first call)
- **bulk** (optional): list of tickets for batch
- **output**: created ticket ID(s) + URL(s)

## Pre-create validation

1. **Project exists & accessible** — confirm the destination
2. **Issue type valid** for project — some projects don't accept all types
3. **Required fields populated** — projects often require labels / components / priority
4. **Assignee exists** — username valid in system
5. **Priority within allowed set** — Highest / High / Medium / Low etc.
6. **Labels controlled vocabulary** — if project uses managed labels, snap to canonical
7. **Description format** — Jira uses ADF / wiki, Linear uses markdown, ServiceNow uses HTML; convert if needed
8. **Attachment size limits** — system-specific
9. **PII / secrets in description** — pre-scan via [[audit-pii]] for non-public fields
10. **Duplicates** — check open tickets with similar summary; surface possible duplicates before creating

## Workflow

1. **Confirm system + auth** — OAuth / PAT / API key valid; permissions confirmed
2. **Validate inputs** — see pre-create list
3. **Detect duplicates** — search by similar summary / labels in the project; surface for user
4. **Show preview** — final ticket fields before create
5. **Create** — API call; capture ticket ID + URL
6. **Set additional fields** — if multi-step (e.g. add to sprint, set custom workflow state)
7. **Add links / mentions** — for related tickets
8. **Add attachments** — upload separately if API requires
9. **Confirm creation** — verify ticket fetched back matches what was sent
10. **For bulk**:
    - Process in chunks
    - Throttle to avoid rate limits
    - Track success/fail per ticket
    - Provide rollback (delete) instructions if needed

## Templates per source

When tickets are spawned from another skill, default field templates:

| Source | Issue type | Default labels | Description sections |
|---|---|---|---|
| Meeting action item | Task | meeting, action-item | Context, action, owner, due |
| Bug found in analysis | Bug | analysis-finding | Description, reproduction, severity, impact |
| Compliance gap | Task | compliance, gap | Control, gap, remediation, deadline |
| Vendor condition | Task | vendor-mgmt | Vendor, condition, owner, deadline |
| Customer feedback theme | Story | customer-feedback | Theme, evidence, candidate solution |
| Risk item | Task | risk | Risk, severity, mitigation, owner |
| Incident follow-up | Task | post-incident | Incident ID, finding, action, due |

## Output contract

```json
{
  "system": "jira",
  "created": [
    {
      "ticket_id": "ENG-4827",
      "url": "https://yourorg.atlassian.net/browse/ENG-4827",
      "summary": "Implement automated user deprovisioning from HRIS",
      "assignee": "alice@yourorg.com",
      "priority": "High",
      "labels": ["compliance", "audit-finding"],
      "linked_to": "ENG-4790 (Audit: Access controls)"
    }
  ],
  "duplicates_warned_but_proceeded": [],
  "failed": [],
  "rollback_instructions": "Delete via Jira UI or API; ticket IDs above"
}
```

## Edge cases & failure modes

- **Wrong project** — tickets in wrong project are hard to move; verify first
- **Duplicate creation** — same skill called twice creates two tickets; idempotency keys help
- **Bulk noise** — creating 40 tickets at once can swamp a team; batch with manager review
- **Confidential content in ticket** — Jira is often broadly accessible; audit content
- **Assignee on leave** — check OOO; assign to manager / pool if absent
- **Issue-type field mismatches** — ServiceNow categories ≠ Jira issue types; map carefully
- **Required custom fields** — many orgs have mandatory fields (cost center, etc.); confirm
- **Workflow state** — created tickets land in default state; may need to advance immediately
- **Priority inflation** — bulk-create with all High noise; calibrate
- **Webhook downstream effects** — created tickets trigger automations; expect side effects
- **Permissions for view** — confirm the assignee can actually access the project
- **Internal vs external visibility** — Zendesk / customer-facing systems: confirm visibility setting
- **Cross-system linking** — tickets in Jira + ServiceNow that should be linked; capture both IDs
- **Sandbox / production confusion** — test against sandbox first for destructive operations

## Disclaimers

- Tickets cannot always be deleted (some systems only allow closure); be deliberate
- Bulk creates are visible to teams; coordinate beforehand
- For customer-facing tickets, follow established support workflow

## Related skills

- [[write-meeting-notes]] / [[analyze-meeting]] — source of action items
- [[audit-compliance]] / [[audit-pii]] — source of remediation tickets
- [[analyze-feedback]] — source of product / feature tickets
- [[plan-project]] — when ticket creation supports a project plan
- [[update-crm]] — when CRM record needs the ticket linked
- [[post-update]] — to notify team of created tickets
- [[send-email]] — to notify assignees outside the system
