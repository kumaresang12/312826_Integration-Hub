# Cognee `extract_graph_and_summarize` — Deep Dive (for performance tuning)

A plain-language + source-accurate walkthrough of what happens inside the
`extract_graph_and_summarize` cognify stage, what each Milvus table (collection)
is, how each is used at query time, and where the biggest single-shot
performance levers are. Written **before touching code** so we can decide with
full understanding.

> Source of truth: cognee 1.1.0 as installed at
> `C:\Projects\Reinv.AI\cognee\.venv\Lib\site-packages\cognee`. Key files:
> `tasks/graph/extract_graph_and_summarize.py`,
> `tasks/graph/extract_graph_from_data.py`,
> `tasks/summarization/summarize_text.py`,
> `modules/graph/utils/expand_with_nodes_and_edges.py`,
> `modules/engine/models/Entity.py` / `EntityType.py`,
> `tasks/summarization/models.py`.

---

## 1. The big picture (layman analogy)

Cognify turns a document into a **searchable map** (a *knowledge graph*):

- **Entity** = a specific *thing* the document mentions → `"Japan"`, `"SAP SI"`,
  `"financial stress"`.
- **Entity-type** = the *category* that thing belongs to → `"Country"`,
  `"Program"`, `"RiskPattern"`. (Japan **is a** Country.)
- **Edge** = a *relationship arrow* between two things →
  `SAP SI —located_in→ Japan`.
- **Edge-type / relationship name** = the *label on the arrow* → `"located_in"`,
  `"contains"`, `"has_risk"`.

Every one of these is turned into a **vector (embedding)** so it can later be
searched **by meaning**, not just by keyword.

Two costs dominate cognify, and they share one root driver — **how many
entities/edges the LLM emits**:

1. **Graph extraction** (LLM generating all those nodes/edges) — CPU/token bound.
2. **Embedding** (turning every node/edge/chunk/summary into a vector) — call/payload bound.

---

## 2. What `extract_graph_and_summarize` does (step by step)

The stage runs **two branches concurrently** via `asyncio.gather`. This is why
the Haiku summary is effectively **free** — it hides behind the slower graph
branch.

```
extract_graph_and_summarize            (asyncio.gather of the two branches)
├─ graph_branch   = extract_graph_from_data          (Branch A — the slow one)
│    ├─ relationship_extraction = extract_content_graph      (LLM, per chunk)
│    ├─ existing_edge_lookup    = retrieve_existing_edges     (Neptune read)
│    ├─ graph_expansion         = expand_with_nodes_and_edges (CPU, build objects)
│    └─ graph_integrate         = integrate_chunk_graphs      (orchestrate + dedupe)
└─ summary_branch = summarize_text                   (Branch B — the free one)
     └─ extract_summary                                       (LLM=Haiku, per chunk)
```

### Branch A — graph (`extract_graph_from_data`)

1. **`extract_content_graph`** — *LLM, one call per chunk, run concurrently.*
   This is the substage we log as **`relationship_extraction`**. Sonnet reads the
   chunk text and returns a raw `KnowledgeGraph`: **nodes** (each with `id`,
   `name`, `type`, `description`) and **edges** (each with `source_node_id`,
   `target_node_id`, `relationship_name`). **This is the heavy LLM cost**, and its
   time scales with how many nodes/edges it generates. Chunks run in parallel, so
   the branch wall ≈ the **slowest** chunk.
2. **`retrieve_existing_edges`** — *Neptune read.* Looks up which edges already
   exist in the graph so duplicates aren't re-created.
3. **`expand_with_nodes_and_edges`** — *pure CPU, fast.* Converts the raw LLM
   output into cognee objects:
   - For every node → creates an **`Entity`** (from `node.name`) **and** an
     **`EntityType`** (from `node.type`), and links `Entity.is_a = EntityType`.
   - For every edge → builds a relationship tuple carrying a `relationship_name`.
   - Runs **ontology matching** against each entity/type (this is the source of
     the many `No close match found for '…'` log lines — with **no ontology file
     attached**, nothing matches, and the free-form node is kept as-is).
   - Attaches entities to their chunk via `DocumentChunk.contains`.
4. **`integrate_chunk_graphs`** — orchestrates steps 2–3, dedupes nodes/edges,
   and prepares everything for persistence.

### Branch B — summary (`summarize_text`)

- *LLM, one call per chunk, concurrent.* Calls `extract_summary` (routed to
  **Haiku** via our `FAST_LLM_MODEL` patch) and wraps the result in a
  **`TextSummary`** object linked to its source chunk (`made_from`).
- Key model detail: `TextSummary.metadata = {"index_fields": ["text"]}` → its
  `text` field is what gets embedded.

### After the stage: `add_data_points`

The **next** stage takes **every** object produced above, **embeds the indexed
field of each**, writes the vectors to **Milvus**, and writes nodes/edges to
**Neptune**. This is the embedding-bound stage.

---

## 3. The Milvus tables (collections) — what each is & how it's used

Each collection is named `{Model}_{indexed-field}` (the `index_fields` in each
model's `metadata`). Counts below are from the **single-doc SAP run** (Case 1 /
Case 3).

| Milvus collection | What it stores | Example (SAP run) | Count | Indexed field | Used at query time for… |
|---|---|---|---|---|---|
| `TextDocument_name` | the document node | `SAP SI_DPV_Industry_insights` | 1 | `name` | locating the source document |
| `DocumentChunk_text` | each chunk's **full text** | a full paragraph block | 3 | `text` | raw passage retrieval (RAG over full text) |
| `TextSummary_text` | each chunk's **summary** | condensed gist of a chunk | 3 | `text` | **summary search** + compact LLM context |
| `Entity_name` | every specific thing | `japan`, `financial stress` | **138** | `name` | core semantic entity lookup |
| `EntityType_name` | the categories | `Country`, `Market`, `Industry` | 13 | `name` | filtering / grouping by type |
| `EdgeType_relationship_name` | distinct relationship labels | `contains`, `made_from`, `located_in` | **197** | `relationship_name` | searching by *relationship* meaning |

> **Important:** the **graph structure itself lives in Neptune** (nodes + edges).
> These Milvus collections are the **vector-search index** layered on top. Not
> embedding a collection means you **lose semantic (vector) search over that
> field** — it does **not** delete the underlying graph edges/nodes in Neptune.

### Where summarization is used (specifically)

`TextSummary_text`. At query time, cognee's summary-oriented search and its
graph-completion **context builder** use these condensed texts so the answer LLM
receives the *gist* of each chunk instead of the full text → cheaper, faster
answers, plus a semantic index on the "meaning" of each chunk. It is a
**query-time convenience layer**, not required to build the graph.

---

## 4. Why this matters for latency — the vector-count breakdown

Total vectors embedded in `add_data_points` for the single SAP doc:

```
1  TextDocument_name
3  DocumentChunk_text
3  TextSummary_text
138  Entity_name              ██████████████       39 %
13  EntityType_name
197  EdgeType_relationship_name ████████████████████ 55 %   <-- biggest
-----
355  total
```

- **`Entity_name` (138) + `EdgeType_relationship_name` (197) = 94 %** of all
  embeddings.
- **`EdgeType_relationship_name` alone = 55 %.**
- Embedding is **~91 %** of `add_data_points`, so vector **count** is the primary
  driver of that stage's wall time.
- The same node/edge volume also drives the **LLM extraction** time (more output
  tokens to generate) — so shrinking extracted volume is a **two-for-one** win.

---

## 5. Single-shot tuning levers (ranked)

| # | Lever | Attacks | Expected effect | Risk / precondition |
|---|---|---|---|---|
| 1 | ~~**Skip embedding `EdgeType_relationship_name`**~~ | `add_data_points` | ~~Removes ~55 % of vectors~~ | ❌ **TRIED & REVERTED — DO NOT RE-ATTEMPT.** In this deployment it left the built graph **without relationships** (edges missing / functionally broken), so it was rolled back. The "graceful, ranking-only" theory in §7–8 did **not** hold here. Ruled out. |
| 2 | **Azure `text-embedding-3-large` @ 1024** (Case 2) | `add_data_points` | Smaller vector per remaining item; **Azure keeps batching** | Milvus reset + `COGNEE_EMBED_KEEP_DIMENSIONS=true` + fresh dataset |
| 3 | **Tighter `chunk_size`** (~1800; today auto = 4096 → only 3 chunks) | `relationship_extraction` | More, smaller, parallel LLM calls ⇒ lower per-chunk output ⇒ lower branch wall | Too small loses cross-paragraph relationships |
| 4 | **Constrain extraction output** (ontology / prompt) | **both** stages | Fewer entities/edges ⇒ less to generate *and* less to embed | Changes graph shape; needs a quality check |
| 5 | *(Consider)* skip `EntityType_name` too (only 13 — small) | `add_data_points` | Marginal | Same retrieval-usage caveat as #1 |
| 6 | **Skip `existing_edge_lookup`** (`COGNEE_SKIP_EXISTING_EDGE_LOOKUP=true`) | `graph_branch` critical path | Removes a **4–9s/doc** serial Neptune `has_edges` round-trip **and** frees shared Neptune query capacity for concurrent `add_edges` | Safe — edges `MERGE` idempotently, so no dup edges. Fresh cognify = zero behavior change; re-cognify = redundant-but-idempotent edge re-emit |

> ⚠️ **Lever #1 (EdgeType embedding skip) is RULED OUT.** It was attempted and
> **reverted** because it broke relationships in the built graph (functional
> regression — the graph came back with no edges). Sections 6, 7 and 8 below
> describe the *design* of that skip and are retained only as a record of why the
> "safe/ranking-only" reasoning was wrong in practice. **Do not re-enable
> `COGNEE_SKIP_EDGETYPE_EMBEDDING`.**

**Recommended single-shot combination:** **#2 + #3** — shrink the vector size and
parallelize extraction **without** touching EdgeType or extraction quality.
Lever **#4** is the deeper structural fix if we later want to shrink the graph
itself.

---

## 6. The one decision that gates lever #1

**Which cognee search types does the app actually use?**

- If searches are entity- / chunk- / summary-oriented (e.g. `GRAPH_COMPLETION`,
  `RAG_COMPLETION`, `CHUNKS`, `SUMMARIES`, `INSIGHTS` that traverse graph edges
  from entity hits) → **`EdgeType_relationship_name` vector search is likely
  unused** → **safe to skip embedding it** (lever #1).
- If any search does **semantic similarity directly on relationship names**
  (find edges whose *label* is similar to a query) → **keep it embedded.**

Next step: confirm the retrieval pattern against
`docs/cognee_retrieval_scoping_and_latency.md` and the search wrappers in
`run_upstream_cognee.py`, then decide #1 and wire the skip.

---

> ⚠️ **SECTIONS 7 & 8 ARE HISTORICAL / RULED OUT.** The EdgeType-embedding skip
> they design was implemented, **broke relationships in the built graph**, and was
> reverted. Kept only to document why the reasoning below did not hold. Do not
> re-enable `COGNEE_SKIP_EDGETYPE_EMBEDDING`.

## 7. Where `EdgeType_relationship_name` is used at query time (measured)

The edge-type vector collection is queried in **exactly one place**:
`brute_force_triplet_search` (the engine behind graph-RAG). It **force-appends**
the collection to the search list and uses the resulting **edge-relevance
scores** to rank triplets (`Node1 —Edge— Node2`). Plain vector RAG
(`CHUNKS`, `RAG_COMPLETION` chunk path, `SUMMARIES`) does **not** touch it.

**What EM actually issues (verified in this repo):**

| Where | Search type | Uses `EdgeType`? |
|---|---|---|
| `Cognee-Enterprise-Memory/server/backends/cognee.py:729` | **`GRAPH_COMPLETION`** (default) | ✅ yes (triplet ranking) |
| `Cognee-Enterprise-Memory/server/retrieval.py:165` | `CHUNKS` | ❌ no |
| `server/routers/search.py` | `AUTO` resolver (may pick `FEELING_LUCKY`, `CHUNKS`, …); session-aware set = `GRAPH_COMPLETION`, `RAG_COMPLETION`, `TRIPLET_COMPLETION` | ✅ for the graph-RAG members |

**Conclusion:** because graph-RAG is the **default** path, skipping EdgeType is
**not zero-impact** — but it is a **minor, ranking-only, graceful** degradation:

- **No functional break.** A missing collection is caught per-collection
  (`_search_single_collection` / `_search_batch_collection` →
  `except CollectionNotFoundError: return []`), so `edge_distances` is simply
  empty and triplet ranking falls back to **node relevance + default edge
  penalty**.
- **Relationship content is not lost.** Edges are projected from the **graph**
  (`edge_properties_to_project = ["relationship_name", "edge_text",
  "edge_object_id"]`), so the LLM still sees `SAP SI —located_in→ Japan`. Only
  the edge-*label* similarity signal in ranking is dropped.
- **`CHUNKS` / vector-RAG queries: unaffected.**

> If graph-RAG answer quality is sensitive to relationship phrasing, prefer the
> **Azure @1024** lever (makes EdgeType embedding *cheaper via batching*) over
> skipping. Otherwise the skip is a legitimate, reversible ~55 % embedding cut.

---

## 8. Implementation design — EdgeType skip (write + read)

One env flag drives **both** sides. Default **OFF** (stock cognee). Reversible by
restart. Never enable one side without the other.

```
COGNEE_SKIP_EDGETYPE_EMBEDDING=true
```

### 8.1 Write side — don't build/embed the collection

**Why it's safe:** in `add_data_points`, edges are persisted to the graph and
indexed for vectors on **two separate calls** in the same `asyncio.gather`:

```
await asyncio.gather(
    graph_engine.add_edges(edges),                 # -> Neptune (KEEP)
    index_graph_edges(edges, vector_engine=...),   # -> EdgeType_relationship_name (SKIP)
)
```

`index_graph_edges` (`cognee/tasks/storage/index_graph_edges.py`) builds
`EdgeType` datapoints and calls `index_data_points`, which creates + embeds the
`EdgeType_relationship_name` Milvus collection. Neutralizing it to an async
no-op skips the embedding while `graph_engine.add_edges` still writes every edge.

**Patch (in `run_upstream_cognee.py`, applied at startup):** replace the
`index_graph_edges` reference **both** in its source module and in the
`add_data_points` namespace (which bound the name at import time), and cover the
`custom_edges` path (same name):

```python
def _apply_skip_edgetype_embedding_patch() -> None:
    if os.getenv("COGNEE_SKIP_EDGETYPE_EMBEDDING", "").strip().lower() not in (
        "1", "true", "yes", "on"
    ):
        return
    import importlib

    async def _noop_index_graph_edges(edges_data=None, vector_engine=None):
        return None

    src = importlib.import_module("cognee.tasks.storage.index_graph_edges")
    src.index_graph_edges = _noop_index_graph_edges
    adp = importlib.import_module("cognee.tasks.storage.add_data_points")
    adp.index_graph_edges = _noop_index_graph_edges   # reference used in the hot path

    print("[run_upstream_cognee] EdgeType embedding DISABLED "
          "(COGNEE_SKIP_EDGETYPE_EMBEDDING=true): collection not built; "
          "edges still written to the graph")
```

**Untouched:** `add_nodes`, all node collections (`Entity_name`,
`EntityType_name`, `DocumentChunk_text`, `TextSummary_text`,
`TextDocument_name`), summaries, and `graph_engine.add_edges`.

### 8.2 Read side — don't query the (now-absent) collection

**Why:** `brute_force_triplet_search` force-appends
`EdgeType_relationship_name`. Without a read change it still works (caught +
`[]`), but every graph-RAG query fires a wasted Milvus search. Strip it at the
single method both single- and batch-search flow through:
`NodeEdgeVectorSearch.embed_and_retrieve_distances`.

```python
def _apply_skip_edgetype_retrieval_patch() -> None:
    if os.getenv("COGNEE_SKIP_EDGETYPE_EMBEDDING", "").strip().lower() not in (
        "1", "true", "yes", "on"
    ):
        return
    import importlib
    mod = importlib.import_module(
        "cognee.modules.retrieval.utils.node_edge_vector_search"
    )
    NodeEdgeVectorSearch = mod.NodeEdgeVectorSearch
    _orig = NodeEdgeVectorSearch.embed_and_retrieve_distances

    async def _patched(self, *args, **kwargs):
        cols = kwargs.get("collections")
        if cols:
            kwargs["collections"] = [c for c in cols if c != self.edge_collection]
        elif len(args) >= 3 and isinstance(args[2], list):   # positional collections
            args = list(args)
            args[2] = [c for c in args[2] if c != self.edge_collection]
        return await _orig(self, *args, **kwargs)

    NodeEdgeVectorSearch.embed_and_retrieve_distances = _patched
    print("[run_upstream_cognee] EdgeType retrieval DISABLED: dropped from "
          "triplet-search collections (node-only ranking; relationship names "
          "still come from the graph)")
```

With the collection removed from the list, `set_distances_from_results` leaves
`edge_distances` empty (its normal "missing collection" shape), `has_results()`
uses node distances, and `map_vector_distances_to_graph_edges([])` applies the
default edge penalty — i.e. clean node-only triplet ranking.

### 8.3 Registration, rollback, verification

- **Register** both in `main()` alongside the other cognify patches.
- **Rollback:** unset the flag + restart; new cognify rebuilds the collection.
  (Datasets cognified while skipped won't have it until re-cognified.)
- **Verify write:** cognify log shows **no** `Created Milvus collection:
  …__EdgeType_relationship_name` and no `Upserted N … EdgeType_relationship_name`;
  `add_data_points` `embed_cumulative` drops sharply.
- **Verify read:** a `GRAPH_COMPLETION` query's retrieval span shows
  `collection_count` reduced by one and no `EdgeType_relationship_name`.
- **Quality gate:** run representative graph-RAG questions with flag OFF vs ON;
  keep ON only if answer quality holds.

---

## 8b. Implementation — `existing_edge_lookup` skip (lever #6)

**What it is.** `integrate_chunk_graphs` calls `retrieve_existing_edges(...)`
before `expand_with_nodes_and_edges`. That is one `graph_engine.has_edges(...)`
query per document (the `existing_edge_lookup` substage). On Neptune Analytics it
`UNWIND`s every candidate edge (structural `exists_in` / `mentioned_in` / `is_a`
plus all graph edges) doing an `id()` point-lookup each — **4–9s per document**,
sitting **serially on the graph branch** (expand needs its result) and consuming
shared Neptune capacity that competes with the concurrent `add_edges`/`add_nodes`
writes.

**Why skipping is safe.** Its only job is to pre-fill `existing_edges_map` so
`expand_with_nodes_and_edges` doesn't re-append an already-present edge. But every
persistence path is **idempotent**: Neptune `add_edges` (and the partition
adapter) use `MERGE ... ON CREATE/ON MATCH`, and the relational upsert is
`ON CONFLICT DO NOTHING`. So an empty map cannot create duplicate edges.

- **Fresh cognify** (graph-build workflow): map is empty anyway → **behavior-neutral**, pure latency win.
- **Re-cognify of a populated dataset**: existing edges get re-`MERGE`d (no-op update) and their distinct relationship-names re-embedded once → **redundant but idempotent**, never incorrect.

**Wiring.** `_apply_skip_existing_edge_lookup_patch()` in `run_upstream_cognee.py`
rebinds `retrieve_existing_edges` to an async no-op returning `{}` at all three
reference sites (source module, `cognee.modules.graph.utils` re-export, and the
hot `extract_graph_from_data` binding used by `integrate_chunk_graphs`). Flag
`COGNEE_SKIP_EXISTING_EDGE_LOOKUP` (default **OFF**; flipped **ON** by
`COGNEE_PERF_TUNE`). Registered **before** substage-timing so the
`existing_edge_lookup` line still prints at **~0.00s** as proof. Reversible by
unsetting the flag + restart.

**Verify.** Cognify log shows `existing_edge_lookup call≈0.00s` (was 4–9s) and the
`neptune.query` bursts attributable to `has_edges` disappear from the graph branch.

---

## 9. Cross-references

- `docs/cognee_local_cognify_benchmarks.md` — stage/substage timings (Cases 1,
  1b, 3) that produced the counts above.
- `docs/cognee_performance_tuning.md` §16 — LiteLLM proxy action items
  (accuracy-neutral embedding-path fixes) that complement the levers here.
