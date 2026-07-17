# Internationalization (i18n) — Integration Hub Analysis & Implementation Plan

> Status: Analysis / planning document
> Scope: Integration Hub (IH) backend changes required to support multilingual
> user experience. Canvas / Canvas BFF owns translation of fixed UI labels and
> error messages via a shared key catalog.

---

## 1. Goal

Let users receive the experience in their preferred language (e.g. `en`, `ja`,
`de`, `fr`, `es`, `de-DE`, `en-US`) without translating deep backend systems.

Responsibility split:

| Who | Handles |
|---|---|
| **Integration Hub (IH)** | Makes the AI conversation reply in the user's language |
| **Canvas / Canvas BFF** | Translates fixed UI labels and error messages using a key dictionary |

IH is the "brain" that talks to the user in their language. Canvas is the
"screen labels" that show `Loading…`, `Approved`, etc. in the right language.

---

## 2. How the locale reaches IH

Canvas sends the desired language on each request. IH resolves it in this
priority order:

1. `locale` in the request body (highest priority) — e.g. `"ja"`
2. `x-locale` header — e.g. `ja`
3. `Accept-Language` header — normal browser-style preference
4. If nothing is sent → default English (`en`)

Applies to chat APIs (`/v1/chat/completions` and `/v1/chat/completions/stream`)
and, for consistency, journey APIs.

---

## 3. What changes in IH (mapped to files)

### 3.1 Accept & propagate `locale`

- `src/reinvention_ai_integration_hub/routers/chat.py`
  - `chat_completions` and `chat_completions_stream` resolve locale from the
    three sources above.
- `src/reinvention_ai_integration_hub/models/chat_completion.py`
  - Add optional `locale: str | None` to `ChatCompletionRequest`.
- **New:** `src/reinvention_ai_integration_hub/utils/locale.py`
  - `resolve_locale(body_locale, x_locale, accept_language)` — priority + default.
  - Normalize/validate values (`ja`, `de-DE`, `en-US`).
  - `build_locale_instruction(locale)` — returns the prompt line:
    > "Write user-facing text in the user's language (locale: `ja`). Keep
    > technical JSON / payload structure unchanged."

### 3.2 Inject the language instruction into prompts (do NOT translate skills)

- `src/reinvention_ai_integration_hub/services/journey_builder_service.py`
  - `chat_completion` / `chat_completion_stream` accept a `locale` param and
    thread it down.
- `src/reinvention_ai_integration_hub/services/context_builder_service.py`
  - Append the locale instruction to the assembled system prompt.
- Skill `.md` files in `skills/` stay English (matches the "did NOT change" scope).

### 3.3 Stable keys for status / UI labels

- `src/reinvention_ai_integration_hub/core/planning_orchestrator.py`
  - Keep `MSG_*` / `EVENT_STATUS_*` constants as **English fallback**.
  - `build_agent_activity_event` also emits an `eventMessageKey`
    (e.g. `agent_activity.context_gathering`).
  - Canvas translates the key; `eventMessage` stays as the English fallback.

### 3.4 Enterprise Memory locale pass-through

- `src/reinvention_ai_integration_hub/services/document_retrieval_service.py`
  - Pass the resolved locale to Enterprise Memory when it is not `en`, so
    retrieval can better match the user's language.

### 3.5 Docs + contract

- `openapi.yaml` — add `x-locale`, `Accept-Language` params and `locale` body
  field to both chat endpoints (and journey endpoints for consistency).
- **New:** `docs/i18n_canvas_bff.md` — how Canvas/BFF should integrate.
- **New:** `docs/i18n_message_catalog.json` — translation dictionary
  (en / ja / de / fr / es).

---

## 4. Conflicts from IH's side (the risky parts)

### 4.1 Semantic cache is locale-blind — **biggest conflict**

- File: `src/reinvention_ai_integration_hub/routers/chat.py` (`_semantic_cache_gate`,
  cache key construction).
- Problem: The cache key is built from the request **without** locale. A
  Japanese user can receive an English cached answer populated by an earlier
  English user (and vice-versa).
- Fix: Include the resolved locale in the cache key / gate so caches are
  partitioned per language. Without this, i18n silently breaks on cache hits.

### 4.2 Event schema explicitly forbids free-form text

- File: `src/reinvention_ai_integration_hub/core/planning_orchestrator.py`
  ("Fixed eventMessage labels — no free-form text allowed").
- Aligned with the "stable key" approach: IH must **not** translate
  `eventMessage` itself — it adds `eventMessageKey` and lets Canvas own
  translation.
- Requires a coordinated, **additive** (backward-compatible) contract update
  with Canvas / BFF.

### 4.3 Cached content is stored already-translated

- If an AI reply is cached in Japanese, the stored payload is Japanese.
  Combined with 4.1, locale **must** be part of cache identity to avoid
  cross-language contamination.

### 4.4 LLM may translate technical payloads

- The requirement insists JSON / `EXECUTION_PAYLOAD` / tool names stay English.
- The locale instruction must be explicit ("keep JSON / payload structure and
  values unchanged"), and ideally validated by
  `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` so a
  mis-translated schema still parses.

### 4.5 Locale must survive the whole streaming path

- Flow: `chat_completions_stream` → `journey_builder_service` →
  `context_builder_service` → emitter.
- Any layer that reconstructs the request (e.g. cache `model_copy(deep=True)`)
  must preserve `locale`.

---

## 5. Managing hardcoded responses

Two distinct categories — handled differently.

### 5.1 Fixed UI / status strings → move to keys, Canvas translates

Source: `MSG_*` / `EVENT_STATUS_*` constants in `planning_orchestrator.py`.
Do **not** translate them in IH. Keep the English string as fallback and attach
a stable key.

| Constant | English (fallback) | Key emitted |
|---|---|---|
| `MSG_CONTEXT_GATHERING` | Context Gathering | `agent_activity.context_gathering` |
| `MSG_CONTEXT_GATHERED` | Context Gathered | `agent_activity.context_gathered` |
| `MSG_REFINING` | Refining | `agent_activity.refining` |
| `MSG_PLAN_READY` | Plan Ready | `agent_activity.plan_ready` |
| `MSG_REVIEWING` | Reviewing | `agent_activity.reviewing` |
| `MSG_APPROVED` | Approved | `agent_activity.approved` |
| `MSG_EXECUTING` | Executing | `agent_activity.executing` |
| `MSG_EXECUTED` | Executed | `agent_activity.executed` |
| `MSG_COMPLETE` | Complete | `agent_activity.complete` |
| `EVENT_STATUS_THINKING` | Thinking | `agent_activity.status.thinking` |
| `EVENT_STATUS_PLANNING` | Planning | `agent_activity.status.planning` |
| `EVENT_STATUS_AWAITING_REVIEW` | Awaiting Review | `agent_activity.status.awaiting_review` |
| `EVENT_STATUS_PLAN_APPROVED` | Plan Approved | `agent_activity.status.plan_approved` |
| `EVENT_STATUS_EXECUTING` | Executing | `agent_activity.status.executing` |
| `EVENT_STATUS_COMPLETE` | Complete | `agent_activity.status.complete` |

Add a single `KEY_MAP` next to the constants (one source of truth); every key
lands in `docs/i18n_message_catalog.json`.

### 5.2 Error / fallback strings → decide owner per string

- **User-facing generic / validation errors** → return an error **code/key**
  alongside the English message; Canvas translates via the catalog. Keep the
  English text as fallback.
  - `"An internal error occurred. Please try again later."`
    (`routers/chat.py`) → `error.internal`
  - Trace/transaction/product-caller validation errors
    (`utils/validation.py`) → `error.invalid_trace_id`,
    `error.invalid_transaction_id`, `error.invalid_product_caller`
- **AI-generated fallbacks** (model output, not fixed labels) → route through
  the **locale prompt instruction**, not the catalog.
  - e.g. `"Reviewed your request and determined the best approach to respond."`
    in `helpers/stream_response_builder.py`.

**Recommended pattern:** a small `KEY_MAP` / catalog helper in
`utils/locale.py` mapping each hardcoded English string to a stable key. IH
keeps emitting English as the safe fallback and adds the key; Canvas owns the
actual translation. This keeps Temporal / agents / matching untouched and stays
low-risk.

---

## 6. What we intentionally do NOT change

- Agent matching logic
- Temporal workflow / agent execution internals
- Translating whole skill instruction files (`skills/*.md`)
- Translating technical JSON schemas and payloads

These remain English under the hood. Users still see localized conversation and
UI labels.

---

## 7. End-to-end flow

1. User picks language in Canvas (or browser language is used).
2. Canvas / BFF sends that language to IH (`locale` body / `x-locale` /
   `Accept-Language`).
3. IH resolves locale and instructs the AI: "Reply in this language."
4. IH streams AI content + status events (with translation keys).
5. Canvas / BFF translates fixed labels / errors using the catalog.
6. User sees a multilingual experience.

---

## 8. Suggested implementation order

1. `utils/locale.py` + locale resolution in the chat router.
2. Locale-aware cache key (the critical conflict — Section 4.1).
3. Prompt instruction injection (`context_builder_service`).
4. Event `eventMessageKey` (`planning_orchestrator`).
5. OpenAPI update + `docs/i18n_canvas_bff.md` + `docs/i18n_message_catalog.json`.

---

## 9. Files / docs to know about

| Item | Purpose |
|---|---|
| `docs/i18n_canvas_bff.md` | How Canvas / BFF should integrate |
| `docs/i18n_message_catalog.json` | Translation dictionary for labels and common errors |
| `openapi.yaml` | API contract updated with locale headers / fields |
| `src/reinvention_ai_integration_hub/utils/locale.py` | Core locale helper logic in IH |

---

## 10. What success looks like

- User language from Canvas reaches IH on chat requests.
- AI replies in that language for user-facing text.
- Fixed UI status / error text can be localized in Canvas without changing
  Temporal / agents.
- Technical payloads remain stable and English.

---

## 11. Simple summary — What already exists vs What needs to be done

### What already exists today

- Chat APIs `/v1/chat/completions` and `/v1/chat/completions/stream` are working.
- Requests already read headers: `tenant-id`, `x-productCaller`,
  `x-transactionId`, `trace-id`.
- Status/activity events already have fixed English labels
  (`Context Gathering`, `Plan Ready`, `Approved`, etc.).
- Event system already enforces "fixed labels, no free text".
- Enterprise Memory document search is already connected.
- Semantic cache (Redis) is already running for chat responses.
- Error and fallback messages already exist, but only in English.

### What needs to be done

- Read the user's language from `locale` body, `x-locale` header, or
  `Accept-Language` header (default `en`).
- Add a `locale` field to the chat request model.
- Create a new helper file `utils/locale.py` to resolve the language and build
  the AI instruction.
- Add a short instruction to the AI prompt telling it to reply in the user's
  language (keep JSON/payload in English).
- Add a stable `eventMessageKey` next to each fixed status label so Canvas can
  translate it.
- **Fix the cache to be language-aware** (add locale to the cache key) — most
  important, otherwise a user may get another language from cache.
- Pass the language to Enterprise Memory when it is not English.
- Give error/status messages a stable key (Canvas translates, English stays as
  fallback).
- Update `openapi.yaml` and add docs `i18n_canvas_bff.md` +
  `i18n_message_catalog.json`.

### What we are NOT doing

- Not translating skill files (`skills/*.md`).
- Not changing agent matching.
- Not changing Temporal / agent execution.
- Not translating technical JSON schemas or payloads.

---

## 12. Fixed replies in `journey_builder_service.py` (special case)

These are a **third category**, different from status labels (5.1) and error
codes (5.2), and they need their own handling.

### 12.1 Why they are different

The replies below are streamed as `{'type': 'content', ...}` — so they become
the **assistant's chat message**, not a UI status label. Because Canvas renders
`content` verbatim (it is the AI answer), the "stable key → Canvas translates"
trick does **not** apply. And because these strings are built in Python and
**never pass through the LLM**, the locale prompt instruction (3.2) will not
translate them either.

**Conclusion:** for these, IH must produce the text in the user's language
itself, using the catalog — no LLM cost, deterministic.

### 12.2 Fixed reply strings that need catalog entries

File: `src/reinvention_ai_integration_hub/services/journey_builder_service.py`

| Approx line | English (fallback) | Proposed key | Params |
|---|---|---|---|
| ~1075 | `Decision recorded — {decision} for step {step_id}.` | `journey.decision_recorded` | `decision`, `step_id` |
| ~1095 | `Failed to record step decision: {detail}. Please try again.` | `journey.decision_failed` | `detail` |
| ~3261 | `Sorry, I encountered an error while retrieving the phase output data. Please try again.` | `journey.phase_output_error` | — |
| ~3274 | `Understood. I won't generate the PPT now. You can ask me again any time during execution.` | `journey.ppt.declined` | — |
| ~3330 | `Got it! Proceeding with {format} generation now.` | `journey.ppt.proceeding` | `format` |
| ~3459 | `All {N} steps have completed. Generating your {format} now...` | `journey.all_steps_complete` | `count`, `format` |
| ~3553 / ~3659 | `_confirm_reply` (PPT/Word confirmation prompt) | `journey.ppt.confirm` | `format` |

> Interpolated labels that are themselves English words (`document` /
> `presentation`, `approved` / `rejected`) should also be catalog keys so the
> sentence reads naturally in each language.

### 12.3 How to translate them (IH-side catalog)

1. Add each string to `docs/i18n_message_catalog.json` with placeholders:
   ```json
   "journey.ppt.proceeding": {
     "en": "Got it! Proceeding with {format} generation now.",
     "ja": "了解しました。{format} の生成を開始します。",
     "de": "Verstanden! Ich starte jetzt die {format}-Erstellung."
   }
   ```
2. Add a translate helper in `utils/locale.py`:
   ```python
   def t(key: str, locale: str, **params) -> str:
       entry = _CATALOG.get(key, {})
       template = entry.get(locale) or entry.get(_base_lang(locale)) or entry.get("en", key)
       return template.format(**params)
   ```
3. Replace each hardcoded reply (English stays the fallback):
   ```python
   _no_reply = t("journey.ppt.declined", locale)
   _yes_reply = t("journey.ppt.proceeding", locale, format=_aff_format_label)
   ```
4. Thread the resolved `locale` into `chat_completion_stream` (already required
   by 3.1 / 4.5).

### 12.4 Optional — belt-and-suspenders for Canvas

Alongside the translated `content`, also emit the key + params so a Canvas that
prefers its own catalog can re-render:
```json
{"type": "content", "content": "<translated>", "contentKey": "journey.ppt.declined", "params": {"format": "ppt"}}
```
IH still sends translated text as the safe default; Canvas may override.

### 12.5 Summary rule of thumb

- Status / UI labels → key, **Canvas** translates.
- Error codes → key + English fallback, **Canvas** translates.
- Journey `content` replies (this section) → **IH** translates via the catalog
  (they never reach the LLM and render as the chat message).
