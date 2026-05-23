---
name: email_reader
description: Parse email files and threads (.eml, .msg, .mbox, IMAP exports). Extract headers, body (text + HTML), attachments, signatures, quoted history, and thread structure. Use when the user provides email content and wants it cleaned, summarized, threaded, or its attachments processed.
---

# read-email

Parse single emails or whole mailboxes and extract every component: routing headers, MIME parts, plain-text vs HTML bodies, attachments, inline images, signatures, and quoted reply history. Reconstruct thread structure across multiple messages.

## When to use

Invoke this skill when:
- The user supplies `.eml`, `.msg` (Outlook), `.mbox`, `.pst`/`.ost`, or pasted raw email text
- The user wants a thread summarized, attachments extracted, or headers analyzed
- A workflow needs sender/recipient lists, timestamps, or thread reconstruction
- Phishing / security review needs raw headers + SPF/DKIM/DMARC analysis

## Inputs

- **file_path** (required): path to email file, OR raw RFC 5322 text passed inline
- **mode** (optional): `summary` (default — clean body + key headers), `headers`, `attachments`, `thread`, `all`
- **strip_quoted** (optional): `true` (default) — remove quoted reply history from body
- **strip_signature** (optional): `true` (default) — detect and remove signature block
- **output_format** (optional): `markdown` (default), `json`, `plaintext`

## Extraction targets

1. **Routing headers** — `From`, `To`, `Cc`, `Bcc`, `Reply-To`, `Sender`, `Return-Path`
2. **Metadata headers** — `Subject`, `Date`, `Message-ID`, `In-Reply-To`, `References`
3. **Authentication** — `Received-SPF`, `DKIM-Signature`, `Authentication-Results`, `ARC-*`
4. **Routing trail** — full `Received:` chain (top = most recent hop)
5. **Body parts**
   - `text/plain` — preferred for analysis
   - `text/html` — convert to Markdown via `html2text` / `markdownify`
6. **Attachments** — filename, MIME type, size, hash; extract to disk
7. **Inline images** — `cid:` references; extract and replace with file paths
8. **Signature block** — detected via `-- \n` separator or heuristics
9. **Quoted history** — `>` prefixed lines or `<blockquote>` in HTML
10. **Thread structure** — built from `Message-ID` / `In-Reply-To` / `References`
11. **MIME structure** — full tree (useful for forensics)
12. **Encoding** — character set, transfer encoding (`base64`, `quoted-printable`)

## Workflow

1. **Pick the parser**
   - `.eml` / raw RFC 5322: Python `email` stdlib (use `email.parser.BytesParser` + `policy=email.policy.default`)
   - `.msg` (Outlook): `extract-msg` or `oletools`
   - `.mbox`: `mailbox.mbox` stdlib
   - `.pst`/`.ost`: `libpff` (pypff) or `readpst` CLI
   - IMAP live: `imaplib` (read-only mode); never write/delete

2. **Decode safely**
   - Respect `Content-Transfer-Encoding` (`base64`, `quoted-printable`, `7bit`, `8bit`)
   - Respect `charset=`; fall back to `utf-8`, then `cp1252`, then `chardet`
   - Decode RFC 2047 encoded headers (`=?utf-8?B?...?=`) — `email.header.decode_header`

3. **Pick a body**
   - Walk MIME tree; prefer `text/plain` part, fall back to `text/html` → Markdown
   - For multipart/alternative, both representations should already match — use plain
   - Strip `Content-ID` inline images; replace with `![alt](path)` Markdown

4. **Clean the body**
   - Quoted history: strip leading `>` blocks and "On {date}, {person} wrote:" preambles
   - Signature: cut at `-- \n` (RFC 3676), or use ML-based detector (`talon`) for unstructured sigs
   - Disclaimers / footer boilerplate: detect by repeated occurrence across threads

5. **Attachments**
   - Skip parts where `Content-Disposition: inline` AND the cid is referenced in HTML (already handled)
   - For real attachments: save with original filename (sanitized), compute SHA-256
   - Recurse: PDFs → [[read-pdf]], Office docs → [[read-docx]]/[[read-xlsx]]/[[read-pptx]], images → [[read-image]], audio → [[read-audio]]

6. **Thread reconstruction**
   - Group by normalized `Subject` (strip `Re:`/`Fwd:`/`[List]` prefixes) AND walk `References` chain
   - Build a tree: root = message with no `In-Reply-To`; children = messages whose `In-Reply-To` matches a parent's `Message-ID`
   - Sort siblings by `Date`

7. **Security signals (when asked)**
   - Parse `Authentication-Results` for SPF/DKIM/DMARC pass/fail
   - Flag mismatch between `From:` domain and `Return-Path` domain
   - Flag attachments with risky extensions (`.exe`, `.scr`, `.js`, `.lnk`, macro-enabled Office)
   - Surface URLs in body with mismatched display vs href

## Example commands

```bash
# Python: parse a single .eml
python -c "
from email import policy
from email.parser import BytesParser
msg = BytesParser(policy=policy.default).parse(open('input.eml','rb'))
print('From:', msg['from']); print('Subject:', msg['subject'])
body = msg.get_body(preferencelist=('plain','html'))
print(body.get_content())
for part in msg.iter_attachments():
    print('Attachment:', part.get_filename(), part.get_content_type())
"

# Convert .msg → .eml
python -c "import extract_msg; m = extract_msg.Message('input.msg'); m.save(customPath='out', useMsgFilename=True)"

# mbox iteration
python -c "
import mailbox
for msg in mailbox.mbox('archive.mbox'):
    print(msg['Subject'])
"
```

## Output contract

```json
{
  "headers": {
    "from": {"name": "Alice", "address": "alice@example.com"},
    "to": [{"name": "Bob", "address": "bob@example.com"}],
    "subject": "Re: Q4 results",
    "date": "2026-05-20T14:33:00Z",
    "message_id": "<...>",
    "in_reply_to": "<...>"
  },
  "auth": {"spf": "pass", "dkim": "pass", "dmarc": "pass"},
  "body": {
    "text": "Cleaned body without quoted history or signature",
    "html_present": true
  },
  "signature": "Alice Smith\\nVP Eng\\n+1-555-...",
  "quoted_history": "...",
  "attachments": [
    {"filename": "deck.pptx", "mime": "application/vnd.openxmlformats-officedocument.presentationml.presentation", "size": 482133, "sha256": "...", "saved_to": "attachments/deck.pptx"}
  ],
  "thread": [{"message_id": "<...>", "depth": 0, "children": []}]
}
```

## Edge cases & failure modes

- **Encrypted (S/MIME, PGP)** — surface as encrypted; do not attempt to decrypt without a key explicitly provided
- **Malformed MIME** — use `policy=email.policy.compat32` as a fallback; flag the issue
- **Winmail.dat (TNEF)** — extract with `tnefparse`
- **Bounces / DSNs** — parse `multipart/report` per RFC 3464
- **Calendar invites (`.ics`)** — extract event metadata via `icalendar` package
- **Very large mbox (>1GB)** — stream messages; don't load whole file
- **Conversation view exports (HTML printouts)** — fall back to heuristic splitting on "From:" / "Sent:" headers
- **Right-to-left subjects** — preserve directionality
- **Forwarded chains** — both `Fwd:` body inline and as `.eml` attachment; handle both

## Related skills

- [[read-pdf]] / [[read-docx]] / [[read-xlsx]] / [[read-pptx]] — attachments
- [[read-image]] — inline images and screenshots
- [[read-audio]] — voicemail attachments
- [[read-webpage]] — URLs found in body
