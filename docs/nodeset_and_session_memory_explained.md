# NodeSet & Conversation (Short‑Term) Memory — A Plain‑English Guide

This document explains, in simple terms, two features and how they actually work
**at the API level** in this repo:

1. **NodeSet** — how data gets a "label" so many apps can safely share one memory.
2. **Conversation memory** — how the search API remembers earlier turns of a chat
   using a conversation id.

No deep Cognee knowledge is assumed. Where it helps, the real field names and
endpoints are shown so you can map the plain-English idea to the actual code.

---

## Part 1 — NodeSet (labelling data so apps can share one memory)

### The problem it solves (analogy)

Imagine one big shared **filing cabinet** (a *dataset* / *collection*). Several
teams/apps want to store their documents in it, but each app should only *see its
own* documents when searching.

A **NodeSet** is simply a **coloured sticky label** you put on every document (and
every fact extracted from it) as it goes into the cabinet. App "AIG" puts an
`AIG` label on its papers; app "RFP" puts an `RFP` label on its papers. Later,
when someone searches "as AIG", we only pull out papers wearing the `AIG` label.

So NodeSet = **a tag that scopes data to an app inside a shared dataset.**

### The one word that changes name as it travels

The *same* idea has different names at different layers. This trips people up, so
here it is in one table:

| Where you see it | Field name | Example |
|---|---|---|
| EM UI / EM API (what you send) | `app_id` | `"AIG"` |
| Upstream Cognee `/add` (ingest) | `node_set` | `["AIG"]` |
| Upstream Cognee `/search` (query) | `node_name` | `["AIG"]` |
| Inside storage (Milvus + graph) | `belongs_to_set` | `["AIG"]` |

It's all the **same label** — just renamed as it moves from the UI → ingest API →
storage → search API.

> **Not the same thing:** `docset_id` (an internal per-file handle used by
> alerts/policies), `collection_id` (the collection's public id), and the dataset
> name (which scopes the *whole* cabinet, not apps inside it). NodeSet is
> specifically the *app-within-a-dataset* label.

### How the label gets attached — at upload time (the API flow)

The label is attached **when you add files**, not later. Here is the journey:

```mermaid
sequenceDiagram
    participant UI as EM UI
    participant EM as EM API
    participant Up as Cognee (upstream)
    participant Store as Milvus + Graph

    UI->>EM: POST /collections/{id}/files?app_id=AIG
    EM->>Up: POST /add  (datasetName=<collection>, node_set=["AIG"])
    Up->>Store: every document + extracted fact tagged belongs_to_set=["AIG"]
    Note over EM: EM also records (collection, app_id, filename) in Postgres em_files
```

**Step by step (API level):**

1. You upload files to a collection and (optionally) pass `?app_id=AIG`.
   - Endpoint: `POST /api/v1/collections/{collection_id}/files` (Enterprise Memory)
   - Code: `Cognee-Enterprise-Memory/server/routers/collections.py`
2. EM turns that into a list and forwards it to Cognee's ingest API as
   `node_set = ["AIG"]`.
   - Code: `Cognee-Enterprise-Memory/server/backends/cognee.py` → `add_files(...)`
   - Actual call: `POST /api/v1/add` with `datasetName=<collection>` and a
     repeatable `node_set` form field.
3. Cognee core stamps the label onto the document and **everything derived from
   it** (chunks, extracted entities/facts) as `belongs_to_set`.

If you omit `app_id`, the data is ingested **untagged** — it belongs to the whole
dataset and shows up for any search in that collection.

> **Important nuance:** the tag is applied **at `/add`**, *not* at `/cognify`.
> Cognify just embeds and indexes data that is **already** labelled. So the label
> must be provided at upload time.
>
> **Known gap:** when the policy pipeline re-adds a document during cognify
> (`Cognee-Enterprise-Memory/server/policy_pipeline.py`), it currently calls
> `add_files(...)` **without** `node_set`, even though `app_id` was saved in
> `em_files` at upload. Only the direct upload path tags the upstream data today.

### How the label scopes a search (the API flow)

```mermaid
sequenceDiagram
    participant UI as EM UI
    participant EM as EM API
    participant Up as Cognee (upstream)
    participant Milvus as Milvus (vectors)
    participant Graph as Memgraph (facts)

    UI->>EM: POST /collections/{id}/search  { query, app_id:"AIG" }
    EM->>Up: POST /search  (node_name=["AIG"])
    Up->>Milvus: only return vectors where belongs_to_set contains "AIG"
    Up->>Graph: expand facts starting only from those AIG results
    Up-->>EM: answer built from AIG-only data
```

**Step by step (API level):**

1. You search with `app_id` in the body:
   - Endpoint: `POST /api/v1/collections/{collection_id}/search` (EM)
   - Code: `Cognee-Enterprise-Memory/server/routers/search.py`
2. EM forwards it to Cognee's search API as `node_name = ["AIG"]`.
3. The **vector search** applies a filter so only rows whose `belongs_to_set`
   contains `AIG` are returned.
   - Milvus filter builder: `Cognee-Service/upstream_ext/_milvus_nodeset.py`
     (`array_contains_any(belongs_to_set, ["AIG"])`).
4. Graph expansion then starts **only** from those app-scoped results, so the
   final answer stays inside the app's data.

### Why filtering the first step is enough

Every search starts by finding "seed" matches in the **vector store**, then walks
the **graph** outward from those seeds. If the seeds are filtered to `AIG`, the
whole answer stays `AIG`-scoped. (One exception needed a fix: the
`RAG_COMPLETION` and `CHUNKS` search types didn't originally pass the label to the
vector search — this repo patches that in
`Cognee-Service/run_upstream_cognee.py`, function `_apply_retriever_node_name_patch`.)

### Two different "walls" — don't confuse them

There are **two independent isolation levels**:

| Level | What it separates | Mechanism |
|---|---|---|
| **Dataset isolation** | one collection from another | Milvus per‑dataset prefix/DB (`MILVUS_DATASET_ISOLATION`), graph partition |
| **NodeSet (app_id)** | apps *inside the same* collection | `belongs_to_set` tag + filter |

NodeSet is the *finer* label used **within** a shared cabinet. Dataset isolation
is the wall **between** cabinets.

### NodeSet — endpoints cheat sheet

| Endpoint | Where you put the label | Becomes |
|---|---|---|
| `POST /api/v1/collections/{id}/files` (EM) | `?app_id=` query param | `node_set` at `/add` |
| `POST /api/v1/collections/{id}/search` (EM) | `app_id` in JSON body | `node_name` at `/search` |
| `POST /api/v1/add` (Cognee) | `node_set` form field (repeatable) | `belongs_to_set` in storage |
| `POST /api/v1/search` (Cognee) | `node_name` JSON list | vector/graph filter |

---

## Part 2 — Conversation (short‑term) memory at the search API

### The problem it solves (analogy)

By default, each search is **amnesiac** — it answers your question with no memory
of what you just asked. Conversation memory gives the search a small
**notebook** for the current chat: it jots down the back‑and‑forth so a follow‑up
like *"and what about last year?"* is understood in context.

That notebook is keyed by a **conversation id**.

### First, a naming heads‑up

The UI calls it **"conversation mode"**, but the field sent over the API is
literally named **`session_id`**. In this codebase:

- `session_id` = **yes**, this is the conversation id used everywhere.
- `conversation_id` / `thread_id` = **not** used as field names.

So: *"conversation id" = `session_id`.*

### How a conversation is tracked (API flow)

```mermaid
sequenceDiagram
    participant UI as EM UI
    participant EM as EM search router
    participant Up as Cognee (upstream)
    participant Cache as Cognee cache (fs/redis)
    participant LT as Long-term memory (vector+graph)

    UI->>EM: POST /search { query, session_id, query_type }
    EM->>EM: if session_id set but type isn't chat-capable, switch to GRAPH_COMPLETION
    EM->>Up: POST /search { session_id, datasets, search_type }
    Up->>Cache: read earlier turns for this session_id
    Up->>LT: normal retrieval (scoped by app_id if provided)
    Up->>Cache: save this new turn
    Up-->>EM: answer that accounts for the conversation so far
```

**Step by step (API level):**

1. The UI creates a fresh id when you click **"New conversation"** (e.g.
   `ui-conv-abc123`) and sends it as `session_id` on every search in that chat.
   - Code: `Cognee-Enterprise-Memory/ui/index.html` (`convGenSessionId()`).
2. EM checks the search type. Short‑term memory only makes sense for
   **answer‑style** searches, so if you sent a non‑chat type together with a
   `session_id`, EM automatically switches it to `GRAPH_COMPLETION`.
   - Session‑aware types: `GRAPH_COMPLETION`, `RAG_COMPLETION`, `TRIPLET_COMPLETION`.
   - Default it coerces to: `EM_SESSION_SEARCH_DEFAULT_TYPE` (default
     `GRAPH_COMPLETION`).
   - Code: `Cognee-Enterprise-Memory/server/routers/search.py`.
3. EM passes `session_id` through to Cognee's search API.
4. Cognee reads the **earlier turns** for that `session_id` from its **cache**,
   does the normal long‑term retrieval, then **saves the new turn**. The result
   accounts for the conversation so far.

### Where the "notebook" actually lives (important)

- **This repo** only does the **plumbing**: it makes sure `session_id` is accepted
  and passed all the way down to Cognee's search call. It does **not** store chat
  turns in EM's Postgres, the graph, or the vector store.
  - Plumbing lives in `Cognee-Service/run_upstream_cognee.py` (an ASGI middleware
    reads `session_id` from the request, plus a DTO patch and an SDK wrapper).
- **Cognee core** stores the per‑conversation history in its **cache backend**
  (filesystem or Redis), keyed by `session_id`.

> **Must‑have setting:** conversation memory only works when Cognee caching is on:
>
> ```env
> CACHING=true
> CACHE_BACKEND=fs        # or redis
> ```
>
> If caching is **off**, `session_id` is silently ignored — you still get correct
> long‑term answers, just **no** short‑term memory.

### How short‑term and long‑term combine

A single search call does both at once:

- **Long‑term memory** = your ingested documents (vectors + graph), optionally
  scoped by `app_id`/NodeSet.
- **Short‑term memory** = the recent turns of *this* conversation, pulled from the
  cache by `session_id`.

Cognee merges the recent turns into the context it uses to write the answer, so
follow‑up questions are understood without you repeating yourself.

### The search request — fields you can send (EM)

`POST /api/v1/collections/{collection_id}/search`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `query` | string | — | Your question (required). |
| `query_type` | string | `"AUTO"` | e.g. `GRAPH_COMPLETION`, `RAG_COMPLETION`, `CHUNKS`, `INSIGHTS`, `FEELING_LUCKY`. |
| `top_k` | int | `10` | How many matches to consider (1–100). |
| `app_id` | string | null | **NodeSet** scope (Part 1). |
| `session_id` | string | null | **Conversation id** for short‑term memory (Part 2). |

### The search response — useful fields

| Field | Meaning |
|---|---|
| `chunks` | The answer/evidence pieces returned. |
| `resolved_query_type` | The concrete type actually used (e.g. after AUTO or session coercion). |
| `routing_reason` | Why the type changed (AUTO routing / session coercion, etc.). |
| `app_id`, `session_id` | Echoed back so the client can confirm scope + conversation. |
| `policy_evaluation`, `filtered_chunks`, `chunks_filtered` | Any content removed by retrieval policies. |

---

## Putting both together

`app_id` and `session_id` are **independent** and can be used together:

- `app_id` decides **which data** the search is allowed to look at (the *space*).
- `session_id` decides **what conversation context** to remember (the *time*).

Example: chatting "as the AIG app" about a topic across several follow‑up
questions →

```json
POST /api/v1/collections/{id}/search
{
  "query": "and how does that compare to last quarter?",
  "query_type": "GRAPH_COMPLETION",
  "app_id": "AIG",
  "session_id": "ui-conv-abc123"
}
```

- `app_id: "AIG"` → only AIG‑labelled data is searched.
- `session_id: "ui-conv-abc123"` → the earlier turns of this chat are remembered.

---

## Quick reference — key files

| Topic | File |
|---|---|
| Upload → `node_set` (attach label) | `Cognee-Enterprise-Memory/server/routers/collections.py` |
| Search with `app_id` + `session_id` | `Cognee-Enterprise-Memory/server/routers/search.py` |
| Forwarding to upstream `/add` and `/search` | `Cognee-Enterprise-Memory/server/backends/cognee.py` |
| Field/env names | `Cognee-Enterprise-Memory/server/config.py` |
| NodeSet filter for vectors | `Cognee-Service/upstream_ext/_milvus_nodeset.py`, `milvus_adapter.py` |
| Dataset isolation | `Cognee-Service/upstream_ext/_milvus_isolation.py` |
| `node_name` + `session_id` runtime patches | `Cognee-Service/run_upstream_cognee.py` |
| Deeper architecture write‑up | `docs/app_scoping_multi_tenancy.md` |

---

## One‑paragraph summary

A **NodeSet** is a label (`app_id` → `node_set` → `belongs_to_set`) stamped onto
data **when it's uploaded**, so many apps can share one collection yet only see
their own data at search time (`app_id` → `node_name` → a vector filter).
**Conversation memory** is a per‑chat notebook keyed by `session_id` (the
"conversation id"): the search API passes it down to Cognee, which reads prior
turns from its **cache** (requires `CACHING=true`) and blends them with normal
long‑term retrieval so follow‑up questions keep their context.
