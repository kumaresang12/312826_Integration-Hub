---
name: email_writer
description: Professional emails with calibrated tone — outreach, follow-ups, internal updates, customer responses, escalations, declines, apologies, intros. Controls register (formal/neutral/warm), length, and call-to-action clarity. Use when the user asks to "write an email", "reply to this", or "send an update".
---

# write-email

Generate professional emails that get a response or move work forward. Calibrates tone, length, and structure to recipient and purpose. Handles the common patterns: cold outreach, follow-ups, internal updates, customer comms, escalations, declines, apologies, introductions, scheduling.

## When to use

Invoke this skill when:
- The user asks to "write an email", "draft a reply", "send a note", "reach out", "follow up", or similar
- The deliverable is a single message (not a doc) intended for a specific recipient or list
- Tone calibration matters (customer, executive, regulator, candidate, vendor)

For multi-page docs use [[write-memo]] or [[write-report]]; for press releases use [[write-press-release]].

## Inputs

- **purpose** (required): what the email is for (introduce, ask, decline, update, escalate, thank, apologize, schedule)
- **recipient** (required): name + relationship (customer, exec, peer, candidate, vendor)
- **context**: prior thread, relevant facts, links, attachments
- **desired_outcome**: what you want the reader to do
- **tone** (optional): `formal`, `professional` (default), `warm`, `direct`, `apologetic`, `enthusiastic`
- **length** (optional): `tight` (≤80 words, default for replies), `standard` (80–200), `detailed` (200–400)
- **register** (optional): regional/cultural cues — `us`, `uk`, `apac`, `india`, `dach` (affects formality defaults)
- **constraints**: deadlines, things to avoid mentioning, NDAs

## Standard structure

```
Subject: <specific, scannable, ideally with a verb or noun phrase — not "Quick question">

<Greeting matched to relationship>

<Opening line: context anchor OR direct ask. Skip "I hope this finds you well" except in warm/personal contexts.>

<Body: 1–3 short paragraphs OR a tight bulleted list. One idea per paragraph.>

<Clear ask / next step with owner + date if applicable>

<Closing line>

<Sign-off matched to tone>
<Name [+ title + company if cold]>
```

### Subject lines

- Specific > clever. "Q2 budget — need approval by Fri" beats "Quick check"
- Reply: keep `Re:` chain; add `[ACTION]`, `[FYI]`, `[DECISION]` only if the org uses them
- Cold outreach: name the value or shared context ("Re: your talk on X — would love to compare notes")

### Greetings (by register)

- Cold / formal: `Dear Dr. Smith,`
- Professional: `Hi Sarah,` / `Hello Sarah,`
- Warm internal: `Hey Sarah —`
- Group: `Hi team,` / `Hi all,` (avoid `Guys`)
- Unknown name: `Hello,` (never `To whom it may concern` in modern business)

### Sign-offs (by register)

- Formal: `Sincerely,` / `Best regards,`
- Professional default: `Best,` / `Thanks,`
- Warm: `Cheers,` / `Talk soon,`
- After an ask: `Thanks in advance,` (do not abbreviate to "TIA")
- Avoid: `Regards,` (cold), `Best wishes,` (dated), `xoxo`, emoji sign-offs

## Patterns

**Cold outreach**
1. Reason for reaching out (specific signal — their talk, post, mutual contact)
2. Who you are in one line
3. What you want and why it benefits them
4. Low-friction ask (15-min call, reply with availability)

**Follow-up (no response)**
1. Brief context anchor ("circling back on my note from Tue")
2. Restate the ask in one sentence
3. Offer an easy out ("happy to drop this if not a priority")

**Internal update**
1. Headline result/status (BLUF)
2. Key facts (2–4 bullets)
3. Risks/blockers
4. What you need from the reader

**Customer response (issue)**
1. Acknowledge the impact and apologize if warranted
2. State what happened in plain language
3. State what you're doing about it + by when
4. What they should do; how to reach you

**Escalation**
1. State the issue and why escalating now
2. What's been tried
3. What you need (decision, resource, intro)
4. Deadline + consequence of inaction

**Decline**
1. Thank them for the ask
2. Decline clearly — no hedging
3. Reason (one line) if appropriate; or "doesn't fit current priorities"
4. Offer an alternative if you can (intro, future timing)

**Apology**
1. Acknowledge specifically what went wrong
2. Take responsibility — no passive voice ("mistakes were made")
3. State the fix
4. State what changes so it doesn't recur

**Introduction (double opt-in)**
1. Confirm both sides want the intro first
2. One paragraph on each person — name, role, why they should talk
3. Hand off ("I'll let you two take it from here")

## Workflow

1. **Confirm the ask**
   - If purpose / recipient / outcome are unclear, ask 1–2 sharp questions before drafting
   - If replying to a thread, read the thread first (route via [[read-email]] if it's a file)

2. **Pick the pattern** from above; adapt rather than freestyle

3. **Draft tight**
   - Open with the point or the context anchor, not pleasantries
   - One idea per paragraph; ≤4 sentences per paragraph
   - Active voice; concrete nouns; specific numbers and dates
   - Cut every word that doesn't change meaning

4. **Verify the ask is unmissable**
   - Bold it or put it on its own line if there's any chance of being skimmed past
   - Include who, what, when

5. **Tone check**
   - Read it as the recipient. Does it sound like a peer, a subordinate, or a salesperson?
   - Avoid: "Just wanted to…", "Sorry to bother…", "I was hoping…" (these undercut)
   - Avoid: "Per my last email", "As previously discussed" (passive-aggressive)
   - Avoid: "Circle back", "touch base", "synergize" — meaningless

6. **Subject line last**
   - Now that you know what the email actually says, write a subject that previews the decision/ask

7. **Final pass**
   - Names spelled right
   - No "Hi {{FirstName}}" or other template leakage
   - Links work; attachments actually attached
   - Time zones explicit for any time references
   - PII / confidential content appropriate for the recipient

## Output contract

```json
{
  "to": ["sarah@example.com"],
  "cc": [],
  "bcc": [],
  "subject": "...",
  "body_markdown": "Hi Sarah,\\n\\n...\\n\\nBest,\\nA.",
  "attachments": ["..."],
  "tone": "professional",
  "ask": "Reply with two times that work next week",
  "warnings": []
}
```

## Edge cases & failure modes

- **Hostile / litigious context** — recommend legal review; default to factual, dated, neutral language
- **Bad news (layoffs, breach, missed deadline)** — lead with the news, not a buildup; offer next steps
- **Cross-cultural** — adjust defaults: more formal openings in DACH/Japan; titles used in India/Korea; first names common in US/UK/AU; avoid idioms
- **Reply-all temptation** — confirm distribution; default narrower
- **Sensitive recipients on Bcc** — verify before sending; explain why if appropriate
- **Multiple time zones** — always include TZ ("Thu 10:00 PT / 13:00 ET / 18:00 BST")
- **Customer-facing legal phrasing** — never invent policy or commitments; flag for review
- **Auto-translated content** — if writing in a second language, mark and offer the English source

## Related skills

- [[read-email]] — to parse the thread you're replying to
- [[write-memo]] — when the body is really a 1-page document attached to a cover note
- [[write-meeting-notes]] — when the email is a recap of a meeting
- [[write-summary]] — for the "TL;DR" line at the top of a long update
