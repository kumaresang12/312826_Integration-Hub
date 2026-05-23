---
name: update_poster
description: Post to Slack / Microsoft Teams / Discord / Mattermost channels — formatted messages, threaded replies, mentions, attachments, scheduled posts. Use for status updates, announcements, automated digests, alerts, cross-team coordination. Coordinates with other skills (status → post; alert → post; recap → post).
---

# post-update

Operational skill that posts messages to chat channels. Different from drafting content — this skill handles channel selection, formatting per platform, mentions, threading, scheduling, and rate-limit awareness.

## When to use

Invoke this skill when:
- A status update needs to land in a channel ([[communicate-status]] → post-update)
- An incident or alert needs broadcast
- A scheduled digest needs delivery (daily standup roll-up, weekly research summary)
- A meeting recap should be shared with the team
- An announcement needs channel posting (often paired with [[send-email]])
- An automation needs to notify on event

This is an action skill — channel posts are public to channel members and often hard to delete cleanly.

## Inputs

- **platform** (required): `slack`, `teams`, `discord`, `mattermost`, `google_chat`
- **channel** (required): channel name / ID
- **message** (required): content
- **format** (optional): platform-specific markup (Slack mrkdwn, Teams adaptive cards, Discord embeds)
- **thread_parent** (optional): post as reply in a thread
- **mentions** (optional): users, groups, @here, @channel — use carefully
- **attachments** (optional)
- **scheduled_for** (optional)
- **as_user** (optional): user vs bot identity
- **dry_run** (default true on first send)
- **output**: posted message URL / timestamp

## Formatting per platform (essentials)

### Slack
- mrkdwn: `*bold*`, `_italic_`, `~strike~`, `` `code` ``, ```code blocks```
- Mentions: `<@U123>`, `<#C123>`, `<!here>`, `<!channel>`, `<!subteam^S123>`
- Links: `<https://example.com|display text>`
- Block Kit for rich formatting (sections, dividers, fields, buttons)
- Emoji: `:tada:` standard set + custom

### Microsoft Teams
- Markdown subset OR Adaptive Cards (rich)
- Mentions: `<at>name</at>` in Adaptive Card; @mention auto-expanded
- Code blocks supported
- Action buttons via Adaptive Cards

### Discord
- Markdown subset; spoilers `||text||`
- Mentions: `<@USERID>`, `<@&ROLEID>`, `<#CHANNELID>`
- Embeds: rich JSON structure
- Threads: explicit threading model

## Pre-post checklist

1. **Channel correct** — name + workspace; confirm if many similar
2. **Audience appropriate** — channel members include the right people
3. **Sensitive content** — appropriate visibility (public vs private channel)
4. **@here / @channel / @everyone** — use sparingly; only for genuine need
5. **Personal-channel pings vs DM** — confirm route
6. **External (shared) channels** — confirm visibility expectations
7. **PII / secrets in message** — pre-audit via [[audit-pii]]
8. **Tone calibrated to channel norm** — formal channels vs casual
9. **Length** — long posts → threaded; very long → paste-bin or doc link
10. **Time of day** — respectful of timezones; default to scheduled-respectful

## Workflow

1. **Auth + workspace check** — bot / user token valid; permissions to post in target
2. **Channel resolution** — name → ID; handle ambiguous channel names
3. **Format preflight** — render in platform-specific format; preview
4. **Pre-post checklist** — walk the list
5. **For scheduled** — confirm timestamp + TZ
6. **For threaded** — confirm thread parent
7. **For mention-heavy** — confirm each mention is intended
8. **Post**
   - Capture message URL / timestamp
   - Confirm posted
9. **Post-actions** (if applicable)
   - Pin to channel
   - Add reaction
   - Follow-up DM to specific people who need direct attention
10. **For digests** (recurring posts)
    - Template + variable insertion
    - Compare to last digest to avoid duplicates
    - Cadence anchor (Mon 9 AM local; etc.)

## Patterns by use case

### Status update post
- Open with status (emoji indicator + headline)
- TL;DR (3 lines)
- Decisions / actions (linked)
- Asks (named, mention-tagged)
- Link to fuller doc

### Incident alert
- Severity tag in subject
- One-line impact
- Current status (investigating / contained / resolved)
- IC / contact
- Status page link
- Next update time
- Use @here only if action needed from channel

### Meeting recap post
- Title + date
- Attendees
- Decisions
- Actions (with @-mention of owners)
- Link to fuller notes

### Weekly digest
- Consistent template
- Sections: highlights / risks / next week / asks
- Permalink to longer source

### Bot / automation notification
- Clearly identify as automation
- Concise; one screen
- Action link / button (if platform supports)

## Output contract

```json
{
  "platform": "slack",
  "workspace": "yourorg.slack.com",
  "channel": "#proj-identity-migration",
  "posted_at": "2026-05-22T15:32:14Z",
  "message_url": "https://yourorg.slack.com/archives/CXXX/p1234567890",
  "scheduled": false,
  "mentions_used": ["@alice", "@here (justified: blocker requiring immediate input)"],
  "thread_parent": null,
  "follow_ups": ["DM'd @bob with longer detail"],
  "warnings": []
}
```

## Edge cases & failure modes

- **Wrong channel** — public channel post is hard to undo; verify first
- **External / shared channels** — content visible to other org; sensitivity check
- **@channel / @here abuse** — common reason for channel mute / unsubscribe; only when warranted
- **DM vs channel** — sensitive personnel matters never in shared channels
- **Bot identity confusion** — automated posts that look like a user; ensure bot is identifiable
- **Long messages** — Slack truncates >40K chars; Teams cards have limits; chunk or doc-link
- **Rich formatting failures** — preview rendering across clients (mobile differs from desktop)
- **Threaded vs broadcasted threads** — "also send to channel" amplifies; use deliberately
- **Recurring digest noise** — calibrate to genuine value
- **Time zone insensitivity** — automated posts firing at 3 AM local
- **Mass mentions** — DM'ing 50 people from a single bot message is spammy; reconsider
- **External-channel posting** — coordinate with the other org
- **Compliance / audit logging** — many platforms retain; assume long-term record
- **Off-the-record content** — chat is the wrong medium for legal-sensitive discussions
- **Reaction storms** — popular posts attract reactions; not a problem but observe
- **Emoji culture / localization** — emoji meaning varies across cultures

## Disclaimers

- Channel posts are typically retained and discoverable
- For regulated or sensitive content, follow comms policy
- Automated posting at scale should be opt-in for recipients

## Related skills

- [[communicate-status]] — status content
- [[communicate-announcement]] — announcement content
- [[communicate-crisis]] — incident comms
- [[write-meeting-notes]] — meeting recap
- [[create-ticket]] — for follow-up tracked work
- [[send-email]] — for email counterpart of the same comms
