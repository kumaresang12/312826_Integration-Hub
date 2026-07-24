# Onboarding a New Context Source (Config-Driven Connector)

This guide explains how to add a **brand-new retrieval source** to the Context
Builder **without writing any code**. A source is defined purely by config:
three declarative descriptors — `auth`, `request`, `response` — plus the
existing `enterprise_memory` connection block.

- **Locally / dev** (`MOCK_CONFIG=true`): edit
  [config/context_builder_config.json](../config/context_builder_config.json).
- **Production**: insert a row into the `ih_context_builder_sources` DB table.

When a source has a `response` descriptor, `ContextSourceConfig.is_declarative`
is `True` and it is served by the generic `DeclarativeRetriever` engine
(`services/connector/`). Sources without `response` fall back to the legacy
hard-coded branches.

> **Golden rule:** if adding a source needs a code change, the descriptors are
> missing something — extend the config, not the engine.

---

## 1. The four building blocks of a source

Each entry in `context_sources` has this top-level shape:

```jsonc
{
  "name": "my_source",           // unique per tenant
  "enabled": true,
  "askMode": true,               // true = Ask Mode only; false = journey phases
  "eventSource": "MY_SOURCE",    // label emitted in the journey_source SSE event
  "priority": 2,                 // lower = higher priority
  "applicable_phases": ["indicative_journey", "refined_journey"],
  "requires_synthesis": false,

  "enterprise_memory": { /* connection defaults — see §2 */ },
  "auth":     { /* how to authenticate  — see §3 */ },
  "request":  { /* how to call the API  — see §4 */ },
  "response": { /* how to read the API  — see §5 */ }
}
```

| Block              | Required? | Purpose                                                        |
| ------------------ | --------- | -------------------------------------------------------------- |
| `enterprise_memory`| Yes       | Connection defaults: `base_url`, `tenant_id`, timeouts, flags. |
| `auth`             | Optional  | Declarative auth. Omit for `none`.                             |
| `request`          | Optional  | Declarative HTTP request. Omit to reuse legacy request.        |
| `response`         | **Yes**   | Declarative response mapping. **Its presence enables the declarative engine.** |

---

## 2. `enterprise_memory` — connection defaults

Holds the connection info and template variables that `request` templates can
reference. Common fields:

```jsonc
"enterprise_memory": {
  "base_url": "${DOCUMENT_API_BASE_URL}",   // ${VAR} resolved at config load
  "tenant_id": "emtenant1",
  "classification_context": "my_source",
  "language": "en",
  "auth_audience": "${TOKEN_EXCHANGE_AUDIENCES}",
  "similarity_percentage": 15,
  "chunk_limit": 20,
  "timeout": 60
}
```

These values become the template variables available to `request` (see §4).

---

## 3. `auth` schema — how to authenticate

`auth.type` selects a generic mechanism. All endpoints, field paths and
credential env-var references are config.

| `type`               | Use for                              | Key fields |
| -------------------- | ------------------------------------ | ---------- |
| `none`               | No auth header                       | — |
| `token_exchange`     | Keycloak OBO (Enterprise Memory)     | `audience` |
| `credential_token`   | POST credentials, read a token back  | `token_url`, `body`, `token_path`, `expiry_path` |
| `bearer_passthrough` | Inject the caller's subject token    | `inject_header`, `inject_template` |
| `static_header`      | A fixed header (may be a secret)     | `static_header_name`, `static_header_value` |

### Config fields required per auth type

Only the fields listed below are read for each `type`; everything else is
ignored. **Required** = must be present or the call fails / produces no header.
**Optional** = has a safe default.

**`none`** — no fields. No auth header is added.

**`token_exchange`** (Keycloak on-behalf-of exchange)

| Field            | Req? | Notes |
| ---------------- | ---- | ----- |
| `audience`       | **Required** | Keycloak audience to scope the exchanged token. Read from `auth.audience` only — the connector does **not** fall back to `enterprise_memory.auth_audience`. |
| `inject_header`  | Optional | Header the exchanged token is written to. Default `authorization`. |
| `inject_template`| Optional | Value template. Default `Bearer {token}`. |

> ⚠️ **Only use `token_exchange` if the exchange is NOT already done upstream.**
> Today the EM sources receive a token that was already OBO-exchanged by the
> shared `_exchange_token` path, so they use `bearer_passthrough` to avoid a
> double exchange. Pick `token_exchange` here only for a source that should mint
> its own OBO token independently from the caller's subject token.

**`credential_token`** (login endpoint returns a token)

| Field                   | Req? | Notes |
| ----------------------- | ---- | ----- |
| `token_url`             | **Required** | Endpoint that returns the token. |
| `method`                | Optional | HTTP method for the token call. Default `POST`. |
| `body`                  | Optional | Credential payload; use `${env:VAR}` for secrets. |
| `headers`               | Optional | Static headers for the token call. |
| `token_path`            | Optional | Path to the token in the response. Default `token`. |
| `expiry_path`           | Optional | Path to the expiry value; enables caching until expiry. |
| `expiry_format`         | Optional | `strptime` format when expiry is a string. |
| `expiry_buffer_seconds` | Optional | Seconds subtracted from expiry. Default `60`. |
| `timeout`               | Optional | Token call timeout (seconds). Default `30`. |
| `inject_header`         | **Required** | Header the resolved token is injected into. |
| `inject_template`       | Optional | Injected value template. Default `{token}`. |

**`bearer_passthrough`** (forward the token the source was handed)

| Field            | Req? | Notes |
| ---------------- | ---- | ----- |
| `inject_header`  | Optional | Header to inject into. Default `authorization`. |
| `inject_template`| Optional | Value template. Default `Bearer {token}`. |

**`static_header`** (a fixed header, value may be a secret)

| Field                 | Req? | Notes |
| --------------------- | ---- | ----- |
| `static_header_name`  | **Required** | Header name to set. |
| `static_header_value` | **Required** | Header value; may use `${env:VAR}`. |

### 3a. `bearer_passthrough` (typical EM source)


```jsonc
"auth": {
  "type": "bearer_passthrough",
  "inject_header": "authorization",
  "inject_template": "Bearer {token}"
}
```

### 3b. `credential_token` (login endpoint returns a token — e.g. Genwiz)

```jsonc
"auth": {
  "type": "credential_token",
  "token_url": "${GENWIZ_AUTH_URL}",
  "method": "POST",
  "body": {
    "username": "${env:GENWIZ_USERNAME}",   // ${env:...} = secret, resolved at request time
    "password": "${env:GENWIZ_PASSWORD}"
  },
  "token_path": "token",                    // path to token in the auth response
  "expiry_path": "expirationDate",          // optional: caches token until it expires
  "expiry_format": "%d-%m-%YT%H:%M:%SZ",    // strptime format if expiry is a string
  "expiry_buffer_seconds": 60,
  "inject_header": "apiToken",              // header the token is injected into
  "inject_template": "{token}"
}
```

### 3c. `token_exchange` (self-minted Keycloak OBO token)

```jsonc
"auth": {
  "type": "token_exchange",
  "audience": "${TOKEN_EXCHANGE_AUDIENCES}", // required; read from auth.audience only
  "inject_header": "authorization",          // optional, default "authorization"
  "inject_template": "Bearer {token}"        // optional, default "Bearer {token}"
}
```

### 3d. `static_header` (fixed API key / header)

```jsonc
"auth": {
  "type": "static_header",
  "static_header_name": "x-api-key",
  "static_header_value": "${env:MY_SOURCE_API_KEY}"  // secret, resolved at request time
}
```

### 3e. `none` (public / no auth)

```jsonc
"auth": {
  "type": "none"
}
```

> **Secrets never live in config or the DB.** Use the `${env:VAR}` marker (note
> the `env:` prefix). Plain `${VAR}` is interpolated at config load; `${env:VAR}`
> is left untouched and resolved from the process environment at request time.


---

## 4. `request` schema — how to call the API

String values in `headers` / `body` are **templates** resolved from the
retrieval context variables:

`search_query`, `tenant_id`, `classification_context`, `chunk_limit`,
`similarity_percentage`, `language`, `product_caller`, `transaction_id`,
`trace_id`, `ingestion_id`, `source_id`, `base_url` (plus any key you put in
`enterprise_memory`).

Placeholder rules:
- A value that is **exactly one placeholder** (e.g. `"{chunk_limit}"`) keeps the
  variable's **native type** (int/list/etc.).
- Embedded placeholders (e.g. `"Bearer {token}"`) are string-interpolated.
- Non-placeholder literals (e.g. `true`) pass through unchanged.

```jsonc
"request": {
  "method": "POST",
  "path": "/v1/retrieval",                  // appended to base_url; or use "url" for a full URL
  "headers": {
    "Content-Type": "application/json",
    "tenant-id": "{tenant_id}",
    "classification-context": "{classification_context}",
    "x-transactionId": "{transaction_id}"
  },
  "body": {
    "search_query": "{search_query}",
    "chunk_limit": "{chunk_limit}",         // stays an int
    "filter_criteria": { "similarity_percentage": "{similarity_percentage}" },
    "ingestion_id": "{ingestion_id}",
    "source_id": "{source_id}"
  },
  "omit_if_empty": ["ingestion_id", "source_id"]  // drop these body keys when empty
}
```

| Field          | Meaning |
| -------------- | ------- |
| `method`       | HTTP method (default `POST`). |
| `url`          | Full URL template. When empty, `base_url` + `path` is used. |
| `path`         | Path appended to `base_url` when `url` is empty. |
| `headers`      | Header templates. Empty resolved headers are dropped. |
| `body`         | Body templates (nested objects allowed). |
| `omit_if_empty`| Top-level body keys removed when their resolved value is empty. |
| `timeout`      | Request timeout (seconds). |

---

## 5. `response` schema — how to read the API

Maps an arbitrary JSON response into the internal `RetrievedContext` shape.

### Mandatory vs. optional fields

**Schema-wise, no field inside `response` is required** — every field has a
default, so even `"response": {}` validates. What matters is:

| Level | What's "mandatory" | Why |
| ----- | ------------------ | --- |
| Engine activation | The `response` **block itself** must exist on the source | `is_declarative` is `True` only when `response is not None`; without it the source uses the legacy path. |
| Pydantic schema | **Nothing** | All fields default (`results_path="chunks"`, `item={}`, everything else `None`; even `FieldMap.paths` defaults to `[]`). |
| Functionally useful | `results_path` (+ correct value) and `item.text` | So results are found and each element gets a `chunk_text`. Everything else is opt-in. |

**Minimum practical `response`:**

```jsonc
"response": {
  "results_path": "chunks",              // where the array lives ("$" for a root array)
  "item": { "text": { "paths": ["chunk_text"] } }
}
```

Add `similarity`, `id`, `total_results`, `llm_response`, `selected_sa`,
`sa_plan`, `entities` **only** when your source returns them and the consumer
needs them (see the decision ladder in §5d).

### Full example (all fields)

```jsonc
"response": {
  "results_path": "chunks",        // path to the results array; "$" = response root array
  "item": {                        // how each result element becomes a chunk
    "text":       { "paths": ["chunk_text", "text", "content"] },
    "similarity": { "paths": ["similarity_percentage", "cosine_similarity"] },
    "id":         { "paths": ["chunk_id", "id"] }
  },
  "total_results": { "paths": ["total_results"] },
  "llm_response":  { "paths": ["llm_response"] },
  "selected_sa":   { "paths": ["selected_sa"] },   // Method One only
  "sa_plan":       { "paths": ["sa_plan"] },       // Method One only
  "entities":      { /* rich entity mapping — see §5b */ }
}
```

### 5a. `FieldMap` — resolving a single value

Every leaf (e.g. `text`, `similarity`) is a **FieldMap**:

```jsonc
{
  "paths": ["a.b", "c[]"],   // tried in order; first non-empty wins. "$" = current root
  "const": null,             // static value when no paths given
  "default": 100,            // value when nothing resolves
  "transforms": [ /* see §5c */ ]
}
```

Path syntax (see `services/connector/path_utils.py`): dotted keys, a single `[]`
array wildcard, `[0]` index, and `$` for the current root.

### 5b. `entities` — rich Canvas components (e.g. ARC)

For sources that return companion entities, `entities.components` is an ordered
list of **ComponentRule**s. Each `mode` is a generic extraction primitive:

| `mode`           | Extracts                                                           |
| ---------------- | ----------------------------------------------------------------- |
| `map_object`     | Iterate a dict (e.g. `catalog_links`); each value → one link. Key humanised into a label. |
| `array_map`      | Iterate a list (e.g. `client_stories`, featured `assets[].catalog_links`) mapping item fields. |
| `split_contacts` | Read a scalar (optionally `split` on a delimiter) → one component per value. |
| `static_link`    | One component from a single scalar path (e.g. `deep_link`).       |
| `scalar`         | One component from one field (e.g. a description).                |

Example (single rule):

```jsonc
{
  "mode": "split_contacts",
  "source_path": "companion_data.contacts.poc",
  "split": ";",
  "output_type": "contact",
  "value_field": "email",
  "static_fields": { "role": "poc" }
}
```

See the `arc` source in
[config/context_builder_config.json](../config/context_builder_config.json) for a
complete, working `components` list.

### 5c. `TransformSpec` — cleaning up a value

`transforms` run in order on the resolved value. All are pure (no `eval`):

| `op`            | Params                          | Effect |
| --------------- | ------------------------------- | ------ |
| `regex_extract` | `pattern`, `group`, `default`   | Return capture `group` of `pattern`. |
| `regex_strip`   | `pattern`, `replacement`        | Remove every match of `pattern`. |
| `split`         | `delimiter`                     | Split into trimmed, non-empty parts. |
| `to_int` / `to_float` | `default`                 | Numeric coercion. |
| `multiply`      | `factor`                        | Multiply a number. |
| `strip` / `lower` / `upper` | —                   | String normalisation. |

Example (extract a confidence number from text, default 100):

```jsonc
"similarity": {
  "paths": ["$"],
  "default": 100,
  "transforms": [
    { "op": "regex_extract", "pattern": "\\(Confidence:(\\d+)%\\)", "group": 1, "default": 100 },
    { "op": "to_int", "default": 100 }
  ]
}
```

---

## 5d. How the dynamic schema is decided — "what to use vs. what to skip"

The response mapper never assumes a fixed shape. For **every** field it walks a
fixed decision ladder and stops at the first rung that produces a value. This is
what makes one engine read any source. There are four levels of decisions.

### Level 1 — Is a field even present in the descriptor?

The mapper only reads a field if you configured it. Each optional block
(`total_results`, `llm_response`, `selected_sa`, `sa_plan`, `entities`) is
**skipped entirely when omitted** from the `response` descriptor:

```
total_results / llm_response / ... configured?  ── no ──▶  skipped (stays default/None)
                                              └─ yes ──▶  resolve it (Level 2)
```

So a simple Q&A source only needs `results_path` + `item.text`; a Method One
source additionally declares `selected_sa` / `sa_plan`; an ARC-style source adds
`entities`. **You decide what exists by what you write — nothing is forced.**

### Level 2 — Which candidate path wins? (first non-empty)

Inside a `FieldMap`, `paths` are tried **in order** and the **first non-empty
result wins** (`path_utils.pick`). "Empty" means `None`, `""`, `[]`, `{}` or `()`
(`path_utils.is_empty`). This is how one descriptor tolerates several API
dialects without code:

```jsonc
"text": { "paths": ["chunk_text", "text", "content"] }
```

- Response has `chunk_text` → use it, ignore the rest.
- Response has only `content` → the first two resolve empty, `content` wins.
- None present → fall through to Level 3.

> Put the **most specific / preferred** key first and looser aliases after. Order
> is the decision — the engine does not merge, it picks.

### Level 3 — The resolve order for a single value

`resolve_field` applies this exact precedence:

```
1. paths      → first non-empty candidate
2. const      → used only if all paths were empty (or no paths given)
3. transforms → run in order on whatever came out of 1/2
4. default    → used only if the result is STILL empty after transforms
```

Practical reading of "what to use / not use":
- Use `paths` for values that come **from the response**.
- Use `const` for a value that is **always the same** and independent of the response.
- Use `transforms` to **reshape** a value you did get (extract, strip, coerce).
- Use `default` as the **last-resort fallback** when the source gave nothing.

### Level 4 — Choosing the results container and item shape

Two container-level decisions:

- **`results_path`** picks the array to iterate. Use `"$"` when the response
  **is** a top-level array; use a key (e.g. `"chunks"`) when it's nested. If the
  path doesn't resolve to a list, the mapper is defensive: a bare top-level array
  is used as-is, a single object is wrapped into a one-element list, and `None`
  becomes `[]` (`_resolve_results`).
- **`item`** decides how each element becomes a chunk:
  - If `item` is **omitted**, a dict element is passed through **as-is** and a
    scalar is wrapped as `{"chunk_text": str(item)}`. Use this when the API
    already returns chunk-shaped dicts.
  - If `item` is **given**, original dict keys are **preserved** and the mapper
    only **adds/overrides** `chunk_text` / `similarity_percentage` / `chunk_id`
    (plus anything in `extra`) when those resolve to a non-`None` value. A field
    that resolves empty is simply **not written** — it never clobbers existing
    data with `None`.

### Entities: same ladder, plus per-rule isolation

For `entities`, each `ComponentRule` is evaluated independently and its output is
**conditional on data being present** — e.g. `static_link` / `scalar` emit
**nothing** when the source path is empty (`is_empty`), `array_map` skips items
failing `filter_field`, and `split_contacts` drops empty split parts. Crucially,
if one rule throws, it is **logged and skipped** so the rest of the entity still
maps (`_extract_components`). So "what to use" for components is decided
per-rule, per-entity, at runtime from the actual companion data.

### Decision summary

| Question | Decided by | Rule |
| -------- | ---------- | ---- |
| Read this field at all? | presence in descriptor | omitted → skipped |
| Which source key? | `paths` order | first non-empty wins |
| Response value vs. constant? | `paths` vs `const` | `const` only if paths empty |
| Reshape the value? | `transforms` | run in order on the picked value |
| Nothing found? | `default` | used only if still empty |
| Which array to loop? | `results_path` | `"$"` = root array, else nested key |
| Chunk shape? | `item` present? | absent = pass-through; present = enrich only non-empty |
| Emit a component? | per-`ComponentRule` mode | empty source → no output; errors isolated |

---

## 6. Step-by-step: add a source locally

1. Open [config/context_builder_config.json](../config/context_builder_config.json).
2. Append a new object to the `context_sources` array with `name`, `enabled`,
   `priority`, and (for Ask Mode) `askMode: true` + `eventSource`.
3. Add `enterprise_memory` connection defaults (§2).
4. Add `auth` (§3) — omit for `none`.
5. Add `request` (§4).
6. Add `response` (§5) — **required** to activate the declarative engine.
7. Reference any secret only via `${env:VAR}`; add the env var to your shell /
   `.env`.
8. Validate the config parses (see §8).

---

## 7. Step-by-step: add a source in production (DB)

Sources live in the `ih_context_builder_sources` table (one row per source).
The declarative descriptors are JSONB columns:

| Column            | JSON block it stores |
| ----------------- | -------------------- |
| `enterprise_memory` | the `enterprise_memory` object |
| `auth_config`       | the `auth` object |
| `request_config`    | the `request` object |
| `response_config`   | the `response` object |

Other columns: `tenant_id`, `name`, `enabled`, `priority`, `ask_mode`,
`event_source`, `requires_synthesis`, `applicable_phases`.

1. Run the Alembic migrations so the columns exist:
   `alembic upgrade head` (the descriptor columns were added in migration
   `0003_context_source_connector_descriptors`).
2. `INSERT` a row (or `UPDATE` an existing one) for your tenant, placing the
   same JSON you'd use locally into the matching JSONB columns.
3. Keep secrets out of the DB — store `${env:VAR}` markers in `auth_config`, not
   real credentials.
4. The loader reads these columns and builds the same `ContextSourceConfig`, so
   behaviour matches local exactly.

Example (illustrative):

```sql
INSERT INTO ih_context_builder_sources
  (id, tenant_id, name, enabled, priority, ask_mode, event_source,
   enterprise_memory, auth_config, request_config, response_config)
VALUES
  (gen_random_uuid(), 'emtenant1', 'my_source', true, 2, true, 'MY_SOURCE',
   '{ "base_url": "${DOCUMENT_API_BASE_URL}", "tenant_id": "emtenant1", "chunk_limit": 20 }'::jsonb,
   '{ "type": "bearer_passthrough", "inject_header": "authorization", "inject_template": "Bearer {token}" }'::jsonb,
   '{ "method": "POST", "path": "/v1/retrieval", "body": { "search_query": "{search_query}" } }'::jsonb,
   '{ "results_path": "chunks", "item": { "text": { "paths": ["chunk_text"] } } }'::jsonb);
```

---

## 8. Validate before shipping

Confirm the config parses through the real loader (synchronous — do **not** wrap
in `asyncio.run`):

```bash
MOCK_CONFIG=true \
GENWIZ_SEARCH_URL=... GENWIZ_AUTH_URL=... \
DOCUMENT_API_BASE_URL=... TOKEN_EXCHANGE_AUDIENCES=aud \
ASK_MODE_MIN_SIMILARITY=10 \
PYTHONPATH=src/reinvention_ai_integration_hub \
python -c "from services.context_builder_service import load_context_builder_config; \
cfg=load_context_builder_config('default'); \
[print(s.name, s.is_declarative, s.auth.type if s.auth else None) for s in cfg.context_sources]"
```

Each migrated source should print `is_declarative=True` and its auth type.

Run the connector tests:

```bash
python -m pytest tests/test_connector_path_utils.py \
  tests/test_connector_request_builder.py \
  tests/test_connector_response_mapper.py \
  tests/test_context_builder_config_source.py -q
```

---

## 9. Reference — where the engine lives

| Concern                    | Module |
| -------------------------- | ------ |
| Descriptor models          | `models/context_builder.py` (`AuthConfig`, `RequestConfig`, `ResponseConfig`, `FieldMap`, `TransformSpec`, `ComponentRule`, `EntityMap`) |
| Path + transforms + env    | `services/connector/path_utils.py` |
| Auth mechanisms            | `services/connector/auth_engine.py` |
| Request templating         | `services/connector/request_builder.py` |
| Response → RetrievedContext| `services/connector/response_mapper.py` |
| Orchestration              | `services/connector/declarative_retriever.py` |
| Wiring / fallback          | `services/context_builder_service.py` (`_retrieve_from_source`, `is_declarative` gate) |
| DB columns                 | `tenantconfig/database.py` (`ContextBuilderSourceTable`) |
| DB migration               | `migrations/versions/0003_context_source_connector_descriptors.py` |
