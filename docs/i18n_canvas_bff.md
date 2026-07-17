# Internationalization (i18n) — Canvas / Canvas-BFF Integration Guide

This document describes the responsibility split for localizing the Integration
Hub (IH) chat experience and the contract that Canvas / Canvas-BFF must honor.

## 1. Supported locales

Canvas sends one of these codes (aligned with the Canvas language picker):

| User selects | Sent to IH |
| --- | --- |
| German | `de` |
| French | `fr` |
| Portuguese | `pt` |
| Czech | `cs` |
| Hungarian | `hu` |
| Chinese | `zh` |
| Italian | `it` |
| Japanese | `ja` |
| (default) | `en` |

- Regional variants canonicalize to their base language (`de-DE` → `de`,
  `pt-BR` → `pt`, `zh-CN` → `zh`, `ja-JP` → `ja`).
- Any unsupported/unknown value silently falls back to `en`.

## 2. How the caller specifies a locale

IH resolves the locale from three sources, in priority order:

1. Request body field `preferredLanguage` (highest priority).
2. Request header `x-locale`.
3. Request header `Accept-Language` (standard `q`-weighted list).

If none is provided, IH uses `en`.

Canvas-BFF should forward the end user's language on **every** call to
`POST /v1/chat/completions` and `POST /v1/chat/completions/stream`. Sending the
`preferredLanguage` body field is preferred; `x-locale` is an equivalent
alternative. Example request body:

```json
{ "preferredLanguage": "de" }
```

## 3. Responsibility split

| Content type | Localized by | Mechanism |
| --- | --- | --- |
| AI conversation replies (LLM-generated) | **IH** | A language directive is injected into the model prompt based on the resolved locale. Replies come back already in the user's language. |
| IH deterministic/hardcoded replies (journey acks, PPT/doc confirmations, completion messages) | **IH** | Translation catalog (`utils/locale.py` → `t()`), mirrored in [`i18n_message_catalog.json`](./i18n_message_catalog.json). |
| Agent-activity event labels (`eventMessage`, `eventStatus`) | **Canvas / Canvas-BFF** | IH emits a stable, English label **plus** a language-independent key (`eventMessageKey`, `eventStatusKey`). Canvas looks the key up in the shared catalog and renders the localized string. |
| Validation error messages | **Canvas / Canvas-BFF** | IH returns the English `detail` **plus** a stable `x-error-code` response header. Canvas maps the code to a localized string. |

IH never asks Canvas to translate AI replies — those are already localized.
Canvas only localizes the two structured surfaces below.

## 4. Agent-activity events (`eventMessageKey` / `eventStatusKey`)

`build_agent_activity_event` emits, additively and backward-compatibly:

```jsonc
{
  "eventMessage": "Context Gathering",       // English label (fallback)
  "eventMessageKey": "agent_activity.context_gathering", // translate this
  "eventStatus": "Thinking",                 // English label (fallback)
  "eventStatusKey": "agent_activity.status.thinking"     // translate this
}
```

- The `*Key` fields are present only when a mapping exists; otherwise render the
  English `eventMessage` / `eventStatus` as-is.
- Look the key up in [`i18n_message_catalog.json`](./i18n_message_catalog.json)
  under `catalog[<key>][<locale>]`, falling back to `en`, then to the English
  label already on the event.

Reverse maps `event_message_label_to_key` and `event_status_label_to_key` are
included in the catalog JSON for reference.

## 5. Validation errors (`x-error-code`)

`400` responses from ID/product-caller validation carry a stable header:

| `x-error-code` | Catalog key | Params |
| --- | --- | --- |
| `error.invalid_trace_id` | `error.invalid_trace_id` | — |
| `error.invalid_transaction_id` | `error.invalid_transaction_id` | — |
| `error.product_caller_too_long` | `error.product_caller_too_long` | `{max}` |
| `error.invalid_product_caller` | `error.invalid_product_caller` | — |

The response body `detail` stays English (non-breaking). Canvas should prefer
the localized catalog string keyed by `x-error-code` and use `detail` only as a
fallback. `error.internal` is likewise available for generic `500` handling.

## 6. Shared catalog file

[`i18n_message_catalog.json`](./i18n_message_catalog.json) is generated directly
from `utils/locale.py` (the single source of truth). Its shape:

```jsonc
{
  "supported_locales": ["en", "de", "fr", "pt", "cs", "hu", "zh", "it", "ja"],
  "default_locale": "en",
  "catalog": {
    "<key>": { "en": "…", "de": "…", /* … all 9 locales … */ }
  },
  "event_message_label_to_key": { "Context Gathering": "agent_activity.context_gathering", /* … */ },
  "event_status_label_to_key":  { "Thinking": "agent_activity.status.thinking", /* … */ }
}
```

Parameterized entries use Python `str.format` placeholders (e.g.
`{decision}`, `{step_id}`, `{count}`, `{format}`, `{detail}`, `{max}`). Canvas
must substitute the same named params when rendering.

### Regenerating the catalog

The JSON must be regenerated whenever `CATALOG` (or the label→key maps) in
`utils/locale.py` changes, so IH and Canvas never drift:

```bash
python -c "import json; from reinvention_ai_integration_hub.utils import locale as L; \
json.dump({'supported_locales': list(L.SUPPORTED_LOCALES), 'default_locale': L.DEFAULT_LOCALE, \
'catalog': L.CATALOG, 'event_message_label_to_key': L._MESSAGE_LABEL_TO_KEY, \
'event_status_label_to_key': L._STATUS_LABEL_TO_KEY}, open('docs/i18n_message_catalog.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)"
```

## 7. Caching note (no action for Canvas)

The IH semantic/exact response cache is locale-aware: the resolved locale is part
of both the exact cache key and the semantic vector-search filter, so a user in
one language can never receive a cached response generated for another language.
Canvas does not need to do anything for this beyond sending the locale.
