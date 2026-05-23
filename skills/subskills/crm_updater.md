---
name: crm_updater
description: Log activity to Salesforce / HubSpot / Pipedrive / Dynamics — accounts, contacts, opportunities, activities, notes, tasks. Use to capture meeting outcomes, email exchanges, deal updates, and contact additions automatically. Coordinates with other skills (write-meeting-notes → activity log; send-email → email activity).
---

# update-crm

Operational skill to read, create, and update records in a CRM. Different from analysis — this skill writes to the system. Used to close the loop on sales / customer activity: after the meeting / email / call, the CRM should reflect it.

## When to use

Invoke this skill when:
- A meeting recap needs to be logged to the relevant Opportunity / Account
- An email to a contact needs to be associated with the record
- A new contact / lead needs creation
- An opportunity needs stage / amount / close-date update
- A task needs to be created for a rep
- Bulk updates need to flow from an analysis (e.g. account-tier reassignment)
- Deal qualification fields need updating after a call

## Inputs

- **system** (required): `salesforce`, `hubspot`, `pipedrive`, `dynamics`, `zoho`
- **action** (required): `create`, `update`, `log_activity`, `add_note`, `assign_task`, `link_contact`, `bulk_update`
- **object_type** (required): `account`, `contact`, `lead`, `opportunity`, `deal`, `case`, `task`, `activity`, `custom_object`
- **record_id** (required for update): canonical ID
- **lookup_keys** (for find-first-or-create): email, domain, deal name
- **fields** (required): name → value
- **activity_details** (for log_activity): type (call / email / meeting / note), date, duration, participants, subject, body
- **dry_run** (default true on first call)
- **output**: record ID(s) + URLs + status

## Standard activity logging

For meetings:
- **Activity type**: Meeting
- **Date / time**: from calendar event
- **Duration**: actual
- **Participants**: matched to contacts
- **Subject**: meeting title
- **Body**: structured recap (chain from [[write-meeting-notes]])
- **Outcomes**: decisions + actions
- **Related to**: Opportunity / Account
- **Next steps**: as tasks

For emails:
- **Activity type**: Email
- **Date / time**: sent time
- **From / To**: matched to contacts
- **Subject**: email subject
- **Body**: full content or excerpt
- **Direction**: inbound / outbound
- **Related to**: Account / Opportunity

For calls:
- **Activity type**: Call
- **Date / time**: actual
- **Duration**
- **Direction**: inbound / outbound
- **Outcome**: connected / voicemail / no-answer
- **Subject**: short summary
- **Body**: full notes

## Pre-write validation

1. **Record exists** — for update, confirm ID resolves
2. **Permissions** — does the calling identity have write access to the record?
3. **Object / field validity** — fields exist and accept the value type
4. **Required fields** — for create, all required fields present
5. **Picklist / enum values** — snap to canonical values
6. **Currency / amount handling** — multi-currency orgs require currency code
7. **Owner** — does the assigned owner exist and is active?
8. **Duplicate detection** — for create, check for existing record by lookup keys
9. **Audit-sensitive fields** (closed-won amount, stage to closed) — high-impact updates; require confirmation
10. **PII / confidential body** — confirm CRM visibility is appropriate

## Workflow

1. **Auth + connection** — OAuth / API key / managed connection
2. **Resolve record** — find by ID or lookup keys (email, domain, deal name); handle multiple matches
3. **Validate fields** — against system schema
4. **Preview** — show what will change (current vs proposed)
5. **For activity logging**:
   - Create activity record
   - Link to related Account / Contact / Opportunity
   - Include all participants
   - Attach files where applicable (within size limits)
6. **Execute write**
7. **Verify** — re-read the record; confirm changes persisted
8. **For bulk**:
   - Chunk into batches per API rate limit
   - Track success / failure per record
   - Provide rollback / audit trail
9. **Trigger downstream automations** — typically the CRM handles via workflow rules; be aware

## Cross-skill patterns

| Triggering skill | What gets logged |
|---|---|
| [[write-meeting-notes]] | Meeting activity + outcomes + tasks |
| [[send-email]] | Email activity (auto-logging) |
| [[analyze-meeting]] | Decisions / risks added as notes |
| [[research-person]] | New contact created or contact enriched |
| [[research-company]] | New account created or enriched |
| [[compare-vendors]] | Vendor evaluation logged to vendor account |
| [[analyze-feedback]] | Customer health / sentiment notes on accounts |

## Output contract

```json
{
  "system": "salesforce",
  "actions": [
    {
      "action": "log_activity",
      "activity_type": "Meeting",
      "record_id": "00641000003ABCDE",
      "url": "https://yourorg.lightning.force.com/lightning/r/Task/...",
      "linked_to": {"opportunity": "0061000001XYZ", "account": "0011000002LMN"},
      "fields_set": {"subject": "Q3 expansion discussion", "duration_min": 45, "outcome": "Stage advanced to Proposal"}
    },
    {
      "action": "update",
      "object": "opportunity",
      "record_id": "0061000001XYZ",
      "url": "...",
      "changes": [
        {"field": "StageName", "from": "Discovery", "to": "Proposal"},
        {"field": "Amount", "from": null, "to": 240000},
        {"field": "CloseDate", "from": "2026-09-30", "to": "2026-08-31"}
      ]
    },
    {
      "action": "create",
      "object": "task",
      "record_id": "00T1000003TASK1",
      "fields_set": {"subject": "Send proposal v2 by Friday", "assignee": "rep@yourorg.com", "due_date": "2026-05-30"}
    }
  ],
  "warnings": ["Opportunity Amount was previously null — confirm $240K is correct before saving to forecast"]
}
```

## Edge cases & failure modes

- **Closed-won updates from automation** — material to forecast / commission; require confirmation
- **Stage regressions** (moved back from Closed-Won) — should never happen automatically; require user
- **Sensitive fields** (custom forecast, executive notes) — limit auto-write
- **Bulk noise** — auto-logging every email can swamp records; calibrate verbosity
- **Duplicate records** — common; use email / domain as canonical lookup; warn before creating
- **Field schema drift** — admins change field names; refresh schema before bulk updates
- **Permissions** — calling identity lacks write on some records; surface failures explicitly
- **Activity attribution** — log under the right user (rep vs admin assistant vs automation user)
- **Privacy / consent** — for new contact creation in regulated jurisdictions (EU), confirm consent basis
- **Audit logging** — many CRMs log everything; updates are visible
- **API rate limits** — Salesforce in particular; throttle bulk
- **Custom object support** — varies by org; confirm schema
- **Reporting impact** — closing deals retroactively distorts pipeline reports; be deliberate
- **Forecast lock periods** — quarter-end may freeze certain fields; expect failures
- **Workflow rule triggers** — your update may fire downstream automations (email send, Slack post); be aware

## Disclaimers

- CRM is system-of-record for many orgs; treat writes as material
- Forecast-affecting updates should be confirmed by the deal owner
- Audit logs preserve who did what; automation user attribution is visible

## Related skills

- [[send-email]] — when email send should be logged
- [[write-meeting-notes]] — meeting recap source
- [[analyze-meeting]] — decisions and actions from meetings
- [[research-company]] / [[research-person]] — for enrichment data
- [[create-ticket]] — when CRM-driven follow-ups need engineering / support tickets
- [[post-update]] — when CRM updates should also notify a Slack channel
