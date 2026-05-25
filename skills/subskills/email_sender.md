---
name: email_sender
description: Draft and send via connected email — Gmail, Outlook/M365, or SMTP — with attachments, scheduling, threading, and tracking. Use when a drafted email needs actual delivery, not just composition. Coordinates with [[write-email]] for content; this skill handles the send layer.
---

# send-email

Operational skill that takes a finalized email draft and dispatches it through a connected mail account. Different from [[write-email]] (writing content): this skill handles delivery — recipient verification, attachments, scheduling, threading, send-as-permissions, and post-send tracking.

## When to use

Invoke this skill when:
- An email is fully drafted and approved for sending
- A scheduled / delayed send is needed
- A reply needs to be threaded properly within an existing conversation
- Mail-merge style sends to multiple recipients (each personalized)
- Sending requires impersonation / send-as on behalf of a shared mailbox

This is an action skill — confirm before sending; sent emails are not easily recallable.

## Inputs

- **draft** (required): finalized content (from [[write-email]] or user-provided)
- **from** (required): account to send from (verify permissions for shared mailbox / send-as)
- **to** (required): one or more recipients
- **cc / bcc** (optional)
- **subject** (required)
- **attachments** (optional): list of files with paths/IDs
- **send_at** (optional): immediate (default) or scheduled timestamp
- **reply_to_thread** (optional): message ID to thread on (preserves Re: chain)
- **tracking** (optional): read receipts / link tracking — disclose if used
- **per_recipient_personalization** (optional): for mail-merge style
- **dry_run** (optional, default true on first attempt): preview without sending
- **output_format** (optional): send confirmation + message ID

## Pre-send safety checklist

Before any actual send:

1. **Recipients confirmed** — display names + addresses match; no autocomplete mistakes
2. **No sensitive recipient confusion** — common one: "alice@" vs "alex@"
3. **CC vs BCC** — confirm intent; BCC for distribution lists protects recipient privacy
4. **Attachments attached** — verify file count + names + sizes
5. **Attachment content** — has it been audited for PII via [[audit-pii]]? For external sends, verify
6. **Subject line is final** — no `[DRAFT]` / placeholder text
7. **Body has no template leakage** — no `{{name}}`, `[CUSTOMER]` placeholders
8. **Links work** — verify, especially shortened URLs
9. **From correct** — sending from right address (especially with multiple accounts / shared mailbox)
10. **Signature appropriate** — right org / role
11. **Reply-to set correctly** — if redirecting replies elsewhere
12. **Schedule time correct** — TZ explicit; off-hours sends respectful of recipient

## Workflow

1. **Verify connection** — confirm OAuth / API access to the email service (Gmail, M365, Exchange, SMTP)
2. **Permission check** — confirm sender has send rights on the chosen From; for send-as, confirm delegation
3. **Pre-send checklist** — walk every item above
4. **Show preview** — final rendered email with all fields; require explicit OK
5. **For scheduled** — confirm timezone and target time
6. **For thread reply** — confirm correct thread (match Subject + recent messages)
7. **For mail-merge** — generate per-recipient preview; spot-check 2–3 before bulk send
8. **Execute send**
   - Capture message ID
   - Capture timestamp
   - Confirm delivery state (queued / sent / failed)
9. **Post-send**
   - Log send to record (CRM, ticket, mail log)
   - For tracking-enabled sends, configure read-tracking carefully (disclose if used)
   - For Bcc audit list: confirm it includes appropriate record-keeper

## Permission & approval guardrails

- **External-facing emails on behalf of execs** — require explicit confirmation per send; never batch-send for an executive without per-message OK
- **Customer-facing legal language** — require legal/compliance sign-off log if framework requires
- **Mailing-list sends** — require unsubscribe link + sender identification (CAN-SPAM, CASL, GDPR)
- **Mass marketing sends** — typically go via marketing automation, not this skill; refer
- **Disclosure-required content** (earnings, material non-public info) — refuse to send without compliance review

## Mail-merge patterns

When sending personalized to many:

1. **Template + per-recipient fields**
2. **Preview 2–3 randomly chosen** before sending the batch
3. **Send in small batches** — easier to abort if issue surfaces
4. **Throttle** — large bulks can trip spam filters
5. **Tracking opt-in** — comply with privacy laws
6. **Unsubscribe / footer** — mandatory for marketing per CAN-SPAM / CASL / equivalent
7. **Reply handling** — where do replies go? Set Reply-To accordingly

## Output contract

```json
{
  "send_id": "SE-2026-05-22-018",
  "status": "sent",
  "message_id": "<...@gmail.com>",
  "from": "user@example.com",
  "to": ["alice@customer.com"],
  "cc": [],
  "bcc": [],
  "subject": "Following up on yesterday's call",
  "attachments_attached": [
    {"filename": "proposal_v3.pdf", "size_kb": 482, "pii_audit": "passed"}
  ],
  "scheduled_for": "immediate",
  "sent_at": "2026-05-22T15:32:14Z",
  "thread_id": "<original-thread-id>",
  "tracking_enabled": false,
  "delivery_status": "queued_with_provider",
  "warnings": []
}
```

## Edge cases & failure modes

- **Send to wrong recipient** — most common failure; double-confirm
- **Reply-all to large distribution** — confirm reply scope before sending
- **Sending from wrong account** — multiple accounts attached; verify From
- **Calendar invite vs email** — different surface; route accordingly
- **HTML / plain-text mismatch** — provide both versions
- **Encrypted recipient** — S/MIME or PGP if recipient supports; handshake first
- **Sensitive attachment** — confirm encryption-at-transit acceptable; consider encrypted file or secure-share link instead of direct attach
- **Out-of-office reply storms** — for mass sends, monitor; reduce throttle if needed
- **Bounces** — capture hard / soft bounces; remove hard bounces from future sends
- **Spam filter issues** — high-volume new sender; warm up gradually; avoid all-caps / heavy formatting in initial sends
- **Image / tracking blocking** — many clients block by default; don't depend on read receipts
- **Time-zone scheduling errors** — confirm TZ before scheduling
- **Reply threading errors** — sending a "reply" with a new subject breaks the thread
- **GDPR / CASL / CAN-SPAM compliance** — marketing requires consent + unsubscribe; transactional may not
- **Recall / unsend** — limited window in most providers; not a substitute for verification
- **Lost in spam** — if recipient doesn't reply, follow up via different channel
- **Forwarding sensitive content** — confirm distribution policy

## Disclaimers

- Sent emails are difficult to recall; the pre-send check is the safety net
- For regulated communications, follow approval workflows
- Tracking and read receipts have privacy implications; disclose where required

## Related skills

- [[write-email]] — the content-drafting skill
- [[update-crm]] — to log the send to CRM record
- [[create-ticket]] — when send needs to spawn a follow-up task
- [[post-update]] — when a Slack notification accompanies
- [[audit-pii]] — for attachment / body PII pre-check
