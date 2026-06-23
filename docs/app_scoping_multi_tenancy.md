# App Scoping / Multi-Tenancy in a Single Cognee Dataset

> One shared dataset, many applications. Each app's data is tagged with an
> `app_id` (a cognee **NodeSet** / `node_set`) so ingestion, the graph, and
> every search can be scoped to a single app — without giving each app its own
> dataset, collection, or database.

---

## 1. TL;DR

- We store multiple apps' documents inside **one** Cognee dataset (e.g. `RFP`).
- Every chunk/entity is tagged with one or more app names via cognee's
  `node_set` mechanism. Internally cognee calls this `belongs_to_set`.
- On **search**, passing `node_name=["AIG"]` (UI: the *App* dropdown) returns
  only that app's data. No `node_name` ⇒ whole-dataset search.
- The tag is stored in **two** places, automatically:
  - **Graph (Memgraph):** as `NodeSet` nodes + `belongs_to_set` edges/properties — this is cognee-core behaviour, no code change needed.
  - **Milvus (vector):** as a real physical column we added (`belongs_to_set`, `ARRAY<VARCHAR>`) — this was the only gap we had to close.
- **Choosing the retriever matters:** use **RAG_COMPLETION** for fact/table
  lookups, **GRAPH_COMPLETION** for relationship/multi-hop questions. See §7.

---

## 2. The model: `node_set` / `app_id`

cognee already supports partitioning data within a dataset using **NodeSets**.
A NodeSet is just a named tag. We expose it to applications as `app_id`:

| Layer | Name used | Example |
|---|---|---|
| EM API / UI | `app_id` | `AIG`, `VASANTHAPURI` |
| Cognee `/add` | `node_set` | `node_set=["AIG"]` |
| Cognee `/search` | `node_name` | `node_name=["AIG"]` |
| Storage (graph + vector) | `belongs_to_set` | `["AIG"]` |

A node can belong to **multiple** sets (hence an array), and untagged data
stores an **empty** array `[]` so it is only ever returned by unfiltered
(whole-dataset) searches.

---

## 3. New collection structure (Milvus)

`belongs_to_set` is a **real physical, top-level scalar field** in every Milvus
collection our adapter creates — **not** virtual, and **not** buried inside the
`metadata` JSON. It is `ARRAY<VARCHAR>` (a list of strings, since one node can
belong to multiple node_sets).

Every per-type collection (`ds_<uuid>__DocumentChunk_text`,
`ds_<uuid>__EntityType_name`, `ds_<uuid>__Entity_name`, …) has this schema:

| Field | Type | Role |
|---|---|---|
| `id` | `VARCHAR` (primary key) | datapoint id |
| `vector` | `FLOAT_VECTOR` | the embedding |
| `text` | `VARCHAR` | chunk / entity text |
| `metadata` | `JSON` | cognee metadata |
| `belongs_to_set` | `ARRAY<VARCHAR>` | **the app / node_set tags — our addition** |

So each row (one per chunk/entity) physically stores its own `belongs_to_set`
array, e.g. `["AIG"]`. Because it's a real **indexed** scalar field (not inside
JSON), Milvus filters on it directly at query time:

```text
array_contains_any(belongs_to_set, ["AIG"])          # OR  — member of any set
array_contains_all(belongs_to_set, ["AIG", "GTO"])   # AND — member of all sets
```

Clarifications:

- It is **not** a separate collection or table — it's one extra column added to
  each existing per-type collection.
- **Untagged** uploads store `[]`, so they only appear in unfiltered searches.
- The same NodeSet info **also** lives in Memgraph as `NodeSet` nodes +
  `belongs_to_set` edges — cognee-core behaviour, separate from this column.

### See it physically

After your first `add` + `cognify`, run this in the cognee venv:

```python
from pymilvus import MilvusClient

c = MilvusClient(uri="http://localhost:19530")
for name in c.list_collections():
    fields = [f["name"] + ":" + str(f["type"]) for f in c.describe_collection(name)["fields"]]
    print(name, "->", fields)
```

You'll see `belongs_to_set` listed as a field on each collection. A ready-made
script is provided at `Cognee-Service/scripts/inspect_belongs_to_set.py`.

---

## 4. Why fixing only the vector side was "enough"

**Q: Is the tag stored in the graph?** — Yes, already. When you `/add` with
`node_set=["AIG"]`, cognee core writes the tag into the graph itself: it creates
a `NodeSet` node, sets `belongs_to_set` on node properties, and adds
`belongs_to_set` edges. Our vendored Memgraph adapter's `add_nodes` just
persists whatever properties cognee hands it, so the tag rides along with **no
code change**. It also already implements `get_nodeset_subgraph(node_type,
node_name)` for graph-side filtering.

**Q: Did we have to add a column for Milvus?** — Yes, **only** there. The
vendored Milvus adapter was custom and incomplete: it *accepted* the
`node_name` filter but **ignored** it, and its schema was only
`id / vector / text / metadata` — it never stored the tag. Milvus was the single
gap, which is why the fix was Milvus-only.

**Why scoping the vector side is sufficient at query time:** every retriever
(`GRAPH_COMPLETION`, `CHUNKS`, `RAG_COMPLETION`, …) starts from a **vector
search** to find seed nodes, then expands through the graph from those seeds. If
the vector seeds are scoped to one app, the whole downstream result is scoped to
that app.

---

## 5. End-to-end flow

```
Upload (UI: app name)                 Cognify                    Search (UI: App dropdown)
        │                                │                                │
        ▼                                ▼                                ▼
EM POST /collections/{id}/files   cognee builds graph +     EM POST /collections/{id}/search
  ?app_id=AIG                     embeddings; each node       {app_id: "AIG"}
        │                          tagged belongs_to_set=         │
        ▼                          ["AIG"] in BOTH graph          ▼
cognee /add node_set=["AIG"]       and Milvus column         cognee /search node_name=["AIG"]
        │                                                          │
        ▼                                                          ▼
EM records row in em_files                              Milvus filter:
(app_id ↔ filename ↔ collection)                       array_contains_any(belongs_to_set, ["AIG"])
                                                       → seeds scoped → graph expansion scoped
```

---

## 6. Implementation by component

### 6.1 Milvus gRPC adapter — `Cognee-Service/upstream_ext/milvus_adapter.py`

> Only the **gRPC** adapter is implemented/maintained. The REST adapter is not
> required for production.

- **Schema:** `create_collection` adds the `belongs_to_set` `ARRAY<VARCHAR>`
  field (bounds in `_milvus_nodeset.py`: capacity 256, length 512).
- **Write + union on re-cognify:** `create_data_points` populates
  `belongs_to_set` per row and **unions** new tags with (a) tags already stored
  for that id from a prior cognify and (b) duplicate rows in the same batch, so
  re-cognify never drops tags. Uses `upsert` for idempotency.
- **Filter on search:** `search` / `batch_search` translate `node_name` into a
  Milvus expression via the shared `belongs_to_set_filter` helper. Empty
  `node_name` ⇒ empty expr ⇒ unfiltered search.
- **JSON-safe payloads:** `_to_scored_result` coerces the gRPC
  `RepeatedScalarContainer` array to a plain `list` — required because
  `CHUNKS` returns the payload verbatim to the API (otherwise:
  `Object of type RepeatedScalarContainer is not JSON serializable`).
- **Scalar index:** `create_vector_index` also builds an `INVERTED` index on
  `belongs_to_set` (best-effort, idempotent) so app-scoped filters resolve via
  an index lookup instead of a full scan as the number of apps/rows grows.

### 6.2 Shared NodeSet helper — `Cognee-Service/upstream_ext/_milvus_nodeset.py`

Dependency-free (stdlib only) module holding the constants and the filter
builder, so the logic is unit-testable without importing `pymilvus`/`cognee`:

```python
def belongs_to_set_filter(node_name, node_name_filter_operator="OR") -> str:
    if not node_name:
        return ""  # no filter → whole-dataset search
    escaped = [str(n).replace('"', '\\"') for n in node_name]
    literal = "[" + ", ".join(f'"{n}"' for n in escaped) + "]"
    fn = "array_contains_all" if node_name_filter_operator == "AND" else "array_contains_any"
    return f"{fn}(belongs_to_set, {literal})"
```

### 6.3 Retriever patch — `Cognee-Service/run_upstream_cognee.py`

Upstream cognee's `CompletionRetriever` (used by **RAG_COMPLETION**) and
`ChunksRetriever` (used by **CHUNKS**) did **not** forward `node_name` to the
vector engine, so app-scoped RAG/CHUNKS leaked other apps' data.
`GRAPH_COMPLETION` already forwarded it.

`_apply_retriever_node_name_patch()` fixes this with `contextvars`:

- Wraps the public `cognee.api.v1.search.search` to stash `node_name` /
  `node_name_filter_operator` into `ContextVar`s at the request entry point.
- Replaces `get_retrieved_objects` on both retrievers to read those
  `ContextVar`s and pass `node_name` into `vector_engine.search`.
- Provider-agnostic and a no-op when there's no app filter; safe before serving.
- `ContextVar`s are used (not instance state) so the filter propagates correctly
  across the async tasks cognee spawns per request.

### 6.4 EM backend (Cognee-Enterprise-Memory)

- **`server/store.py`** — `em_files` table + `record_files` / `list_files` /
  `list_apps`, with delete-cascade. Tracks `app_id ↔ filename ↔ collection`
  (EM is the only place that knows the `app_id` at upload time).
- **`server/routers/collections.py`**
  - `POST /collections/{id}/files?app_id=AIG` — forwards to cognee
    `/add` with `node_set=[app_id]`, then records rows in `em_files`
    (non-fatal if recording fails).
  - `GET /collections/{id}/files` — returns `apps: [{app_id, count}]` plus the
    file rows (optionally scoped to one `app_id`). Powers the UI Files panel and
    the search App dropdown.
- **`server/routers/search.py`** — accepts `app_id`, sends
  `node_name=[app_id]` to cognee, and **echoes** `app_id` back in the response
  so the UI can badge results.
- **`server/main.py`** — the root `index.html` is served with
  `Cache-Control: no-store, must-revalidate` so UI edits always take effect on
  reload (the SPA is a single unhashed file, otherwise browsers serve a stale
  copy — see §8).

### 6.5 UI — `Cognee-Enterprise-Memory/ui/index.html`

- **Upload:** an *App name* input; the value is sent as `app_id` and shown in
  the upload status.
- **Collection detail:** a **Files** panel with per-app filter chips and a files
  table (distinguishes "All apps" vs untagged).
- **Search:** an **App** dropdown (`<select>`) populated from
  `GET /collections/{id}/files`; "All apps" is always available, and results
  carry per-result app badges from `belongs_to_set`.

---

## 7. When to use RAG_COMPLETION vs GRAPH_COMPLETION

This is the most important operational nuance. App scoping works identically for
both — but the **retriever choice drives answer quality**, independent of
tenancy.

| Use… | For | Why |
|---|---|---|
| **RAG_COMPLETION** | Facts, tables, scoring matrices, "what is X", verbatim detail | Retrieves whole **chunks** (large paragraphs/tables). High text coverage at low `top_k`. |
| **GRAPH_COMPLETION** | Relationships, multi-hop, "who leads X", "how does A relate to B" | Retrieves individual **graph nodes** then expands edges. Great for connections, weak on flat/tabular detail. |
| **CHUNKS** | Raw chunk retrieval (no LLM answer) | Same vector path as RAG; returns chunks directly. |

### Why GRAPH_COMPLETION misses tables (measured)

A scoring **table** decomposes poorly into graph entities — each line item
("Past Smart City Experience – 25 marks") becomes a weak, low-ranked node, so
graph retrieval doesn't pull it at any reasonable `top_k`, while RAG grabs the
whole table from one chunk.

Same query (`"What is the evaluation criteria?"`), `only_context=True`:

**AIG** (more prose-like criteria):

| Retriever | top_k | mentions "evaluat*" |
|---|---|---|
| RAG_COMPLETION | 10 | ✅ |
| GRAPH_COMPLETION | 10 | ❌ |
| GRAPH_COMPLETION | 30 | ✅ (a couple of nodes landed in top-k) |

**VASANTHAPURI** (criteria is a detailed scoring matrix):

| Retriever | top_k | `marks` | `smart city experience` | `qcbs` | `consortium strength` |
|---|---|---|---|---|---|
| RAG_COMPLETION | 10 | ✅ | ✅ | ✅ | ✅ |
| GRAPH_COMPLETION | 30 | ❌ | ❌ | ✅ | ❌ |
| GRAPH_COMPLETION | 60 | ❌ | ❌ | ✅ | ❌ |

Key takeaways:

- In **both** cases the graph result was correctly **scoped** to the right app
  (no cross-app leakage) — tenancy is fine.
- The matrix simply isn't retrievable from the graph **at any `top_k`** because
  the table wasn't extracted into graph nodes. This is a graph-extraction
  characteristic, not a tenancy/`top_k` bug.
- **Recommendation:** route table/fact lookups to **RAG_COMPLETION**. Making
  GRAPH answer tabular questions would require better table extraction during
  cognify (table-to-text preprocessing) — a separate upstream effort.

Comparison harness: `Cognee-Service/scripts/compare_rag_graph.py`.

---

## 8. Operational notes

### What needs a restart vs re-cognify

| Change | Action needed | Re-cognify? |
|---|---|---|
| Milvus adapter code (schema/filter/index/serialization) | Restart **upstream** | No |
| Retriever `node_name` patch | Restart **upstream** | No |
| EM backend (store/routers/main) | Restart **EM** | No |
| UI (`index.html`) | Restart **EM** + hard-refresh browser once | No |
| Backfill index on **existing** collections | Run migration script (§9) | No |

- **No re-cognify** is required for any of the search/index fixes — the
  `belongs_to_set` data is already stored; the changes are query-time + indexing.
- New collections self-index. Existing ones are backfilled by the script in §9.

### UI caching gotcha

The UI is a single unhashed `index.html`. Before the `no-store` header, browsers
served a **stale** copy after edits (symptom: an old datalist input instead of
the new `<select>`, two-line "AIG / 1 file(s)" popover). To force a fresh load:
restart EM, then use **Incognito**, a `?v=N` cache-buster, or DevTools →
Network → *Disable cache* + Ctrl+Shift+R. Confirm the new build by the
single-line `AIG (1 file)` option in the App dropdown.

### Empty App dropdown

The App dropdown only lists apps that have files recorded with an `app_id` for
that collection. One app ⇒ only "All apps" + that app appear; that's expected.
Upload other apps' files with their app name to populate it.

---

## 9. Indexing (`INVERTED`) + migration

- **New collections:** the `belongs_to_set` `INVERTED` index is built
  automatically in `create_vector_index` (idempotent, best-effort).
- **Existing collections:** run the one-shot, idempotent backfill:

```bash
python Cognee-Service/scripts/add_belongs_to_set_index.py
```

It releases each collection that has the field but lacks the index, builds the
`INVERTED` index, and is safe to re-run (reports "already present"). Optional env:
`VECTOR_DB_URL` (default `http://localhost:19530`), `VECTOR_DB_KEY`.

The index turns app-scoped filters into an index lookup instead of a full scan,
which matters as the number of apps and chunks grows.

---

## 10. Diagnostic & utility scripts (`Cognee-Service/scripts/`)

| Script | Purpose |
|---|---|
| `inspect_belongs_to_set.py` | Dump `belongs_to_set` values + distinct tags per collection; test `array_contains_any`. |
| `add_belongs_to_set_index.py` | Backfill the `INVERTED` index on existing collections (idempotent). |
| `compare_rag_graph.py` | Side-by-side RAG vs GRAPH retrieved context for one query/app (RAG-vs-Graph coverage). |
| `test_rag_node_name.py` | Verify RAG_COMPLETION honours `node_name` (AIG vs unscoped). |
| `test_graph_node_name.py` | Verify GRAPH_COMPLETION honours `node_name` (AIG vs VASANTHAPURI). |

---

## 11. Memgraph per-dataset graph isolation (logical partitioning)

App scoping (§2–§7) partitions data **within one dataset** via `node_set`.
This section is about a different, coarser axis: isolating whole **datasets**
from each other inside the **graph**.

### The problem

Memgraph **Community edition is single-database** — there are no per-tenant
databases like Neo4j Enterprise or Milvus collections. cognee's normal ACL flow
(`ENABLE_BACKEND_ACCESS_CONTROL=true`) wants to give each dataset its own
backing graph, but with Memgraph CE every dataset ends up in the **same**
physical graph, so entities from different datasets co-mingle. The vendored
Memgraph dataset-database handler was therefore a pass-through (one shared
graph; `delete_dataset` a no-op).

### The solution: a `__partition__` property

Rather than separate databases (impossible on CE), we tag every node and edge
with a `__partition__` property equal to the dataset's `graph_database_name`
(`ds_<dataset_id>`), and filter **every** query on it. One physical graph, but
each dataset is logically isolated — it can never see another dataset's nodes.

```mermaid
flowchart LR
  subgraph mg [One physical Memgraph graph]
    subgraph pA ["partition ds_A"]
      a1[Entity] --- a2[Chunk]
    end
    subgraph pB ["partition ds_B"]
      b1[Entity] --- b2[Chunk]
    end
  end
  qA["query for ds_A"] -->|"WHERE n.__partition__ = 'ds_A'"| pA
  qB["query for ds_B"] -->|"WHERE n.__partition__ = 'ds_B'"| pB
```

### How it works

- **Feature flag:** off by default. Enable with `GRAPH_DATASET_PARTITION=true`.
  When unset/false, the adapter and handler behave **exactly** as before (single
  shared graph, no `__partition__`, `delete_dataset` no-op) — zero behaviour
  change for existing deployments.
- **Where the partition comes from:** the handler
  (`memgraph_dataset_database_handler.py`) `create_dataset` returns
  `graph_database_name = "ds_<dataset_id>"`. cognee stores that on the
  `DatasetDatabase` row and passes it to `MemgraphAdapter` as `database_name`
  when building the per-dataset graph engine. The adapter captures it as
  `self._partition`.
- **Writes** (`add_node(s)`, `add_edge(s)`): `__partition__` is part of the
  `MERGE` key for nodes (so the **same id in another dataset creates a distinct
  node** instead of merging) and stamped on edges; edge endpoints are matched
  within the partition, so **no edge can ever cross partitions**.
- **Reads** (every `get_*`, `has_*`, traversal, bulk, metrics, feedback,
  triplets, `get_nodeset_subgraph`): a `WHERE <var>.__partition__ = $partition`
  predicate is appended. Because ids are no longer globally unique once
  partitioned, **every id-based lookup** is partition-scoped too. Traversals
  only need the seed scoped — there are no cross-partition edges to follow.
- **Delete** (`delete_node(s)`, `delete_graph`, handler `delete_dataset`):
  scoped to the partition, so a single dataset can finally be dropped in
  isolation — `MATCH (n {__partition__: $partition}) DETACH DELETE n`.
- **Index:** `initialize` also creates an index on `__partition__` so the filter
  resolves via index lookup as datasets multiply.

### Requirements & limitations

- **ACL must be on.** Per-dataset routing only happens when cognee builds the
  graph engine from the stored `DatasetDatabase` row, i.e. with
  `ENABLE_BACKEND_ACCESS_CONTROL=true`. Without ACL, every dataset uses the
  **global** `graph_database_name`, so all data lands in one `__partition__`
  bucket (effectively the legacy shared graph).
- **Fresh ingest required.** Existing nodes/edges have **no** `__partition__`
  property, so after enabling the flag they are invisible to partition-scoped
  queries. Enable the flag, then reset (`scripts/reset_clean.py`) and
  re-ingest. (There is no in-place backfill because pre-existing data has no
  reliable dataset attribution in the shared graph.)
- **Single physical graph still.** This is logical isolation via a property
  filter, not OS/process isolation. It does not provide separate resource
  limits or separate Cypher `USE`-style databases (CE has none).
- **Milvus is unaffected.** Vector isolation already works per-dataset via
  collections; app scoping inside a dataset still uses `belongs_to_set` (§3).

### Files

| File | Change |
|---|---|
| `Cognee-Service/upstream_ext/memgraph_adapter.py` | `__init__` captures `self._partition`; partition helpers (`_pparams`, `_pmap`, `_ponly`, `_pand`, `_pwhere`); every write/read/delete query scoped; `__partition__` index. |
| `Cognee-Service/upstream_ext/memgraph_dataset_database_handler.py` | `create_dataset` returns `ds_<dataset_id>` when the flag is on; `delete_dataset` does a real partition-scoped delete via a `MemgraphAdapter`. |

### Enable

```bash
# 1. Turn on logical partitioning (+ ACL so per-dataset routing happens)
setx GRAPH_DATASET_PARTITION true
setx ENABLE_BACKEND_ACCESS_CONTROL true   # if not already on

# 2. Restart upstream, then reset + re-ingest (existing data has no partition tag)
python Cognee-Service/scripts/reset_clean.py

# 3. Verify after ingesting two datasets: each dataset's search/graph returns
#    only its own partition (no cross-dataset nodes).
```

---

## Appendix A — Milvus container / WSL memory (Podman)

Symptom seen during this work: the Milvus container died with
`panic: etcdserver: leader changed` → `SIGABRT` (exit **134**), repeatedly.

- **Root cause:** the Podman/WSL2 VM had only **2 GiB** RAM, which starves
  Milvus's embedded etcd. This is **not** caused by adapter code.
- **Fix:** create/edit `%USERPROFILE%\.wslconfig` to raise the VM memory:

```ini
[wsl2]
memory=8GB
```

  (host had 31.7 GB, so 8 GB is safe). Takes effect on next VM boot.
- **Possible follow-on blocker:** after `wsl --shutdown`, the VM may refuse to
  start with
  `Logon failure: the user has not been granted the requested logon type ...`
  `Error code: Wsl/Service/CreateInstance/CreateVm/HCS/0x80070569`.
  This is a Windows logon-rights / Group Policy condition (common on
  enterprise-managed machines), **not** a config or app-code issue.
  - **Fix:** **reboot Windows** (clears broken HCS/WSL session state and
    re-applies logon rights). The `.wslconfig` change is already active after
    reboot.
- **Bring-up + verify after reboot:**

```bash
podman machine start
podman start milvus-standalone
podman ps -a
podman machine ssh free -h     # confirm ~8 GB, not 2
```

  Give Milvus ~30–60s to initialize before reset → tagged upload → cognify →
  search.

---

## Appendix B — Quick reference

```text
# Upload tagged with an app
POST /api/v1/collections/{id}/files?app_id=AIG     (multipart files)

# App-scoped search
POST /api/v1/collections/{id}/search
{ "query": "...", "query_type": "RAG_COMPLETION", "top_k": 10, "app_id": "AIG" }

# Apps + files in a collection
GET  /api/v1/collections/{id}/files
→ { "apps": [{ "app_id": "AIG", "count": 1 }], "files": [...] }

# Cognee primitives under the hood
/add    node_set=["AIG"]
/search node_name=["AIG"]   (operator OR → array_contains_any, AND → array_contains_all)
```
