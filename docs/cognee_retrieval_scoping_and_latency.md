# Cognee Retrieval — Dataset Scoping, Cross‑Collection Search & Latency

How storage is partitioned across collections, what happens when you search
**with vs. without** a dataset id, the latency implications, and which retrieval
strategies honour the scoping.

> Grounded in our `PartitionedNeptuneAnalyticsAdapter`
> (`Cognee-Service/upstream_ext/neptune_partition_adapter.py`) and the deployed
> config (`GRAPH_DATABASE_PROVIDER=neptune_analytics`,
> `GRAPH_DATASET_PARTITION=true`, `GRAPH_DATASET_PARTITION_STRICT=true`,
> `MILVUS_DATASET_ISOLATION=collection`, `ENABLE_BACKEND_ACCESS_CONTROL=true`).

---

## 1. Is Cognee a single graph database?

**Yes for the graph; no for vectors.**

| Store | Physical layout | Isolation |
|---|---|---|
| **Graph (Neptune Analytics)** | **One physical shared graph** for all datasets/collections | **Logical** — every node tagged with a `__partition__` property (= dataset); reads filter by it |
| **Vectors (Milvus)** | **One collection per dataset** (`MILVUS_DATASET_ISOLATION=collection`) | **Physical** — separate collections |

So graph data for every collection co‑exists in a single Neptune graph and is
kept apart *logically* by the partition property; vector data is kept apart
*physically* in separate Milvus collections.

### How the graph partitioning works

Our adapter writes `__partition__ = <dataset>` on every node during cognify, and
**every read method is partition‑aware**:

```python
async def get_graph_data(self):
    if self._partition is None:
        return await super().get_graph_data()      # whole shared graph (unscoped)
    # else: MATCH ... WHERE n.__partition__ = $partition   (scoped to one dataset)
```

`self._partition` is set from the dataset’s `graph_database_name` /
`database_name` when Cognee constructs the adapter **for that dataset**. With
`GRAPH_DATASET_PARTITION_STRICT=true`, scoped reads must not leak across
partitions.

---

## 2. Searching with vs. without a dataset id

The scoping key is whether the graph adapter is built **with a partition**
(per‑dataset) or **without** one.

| Call | Graph reads | Vector reads | Result |
|---|---|---|---|
| **With dataset id(s)** | scoped to each dataset’s `__partition__` | that dataset’s Milvus collection | Isolated; multiple ids → per‑dataset fan‑out + merge |
| **Without a dataset id** | resolves **all authorized datasets** and fans out per partition | each authorized dataset’s collection | **Cross‑collection** search across everything you can access |
| (access control OFF / non‑partitioned engine) | `self._partition = None` → sweeps the **entire shared graph** | n/a | True unscoped graph sweep |

Notes:
- With `ENABLE_BACKEND_ACCESS_CONTROL=true`, a "no dataset id" search is bounded
  to the datasets the caller is **authorized** for — it is a per‑dataset fan‑out,
  not one giant unscoped query.
- **EM adds `node_set` (app_id) scoping** on top, so multiple apps can share one
  dataset and still be filtered at search time.

---

## 3. Latency

**Broader scope = higher latency.**

- **Cross‑collection (no dataset id):** Cognee fans out to **each Milvus
  collection** and **each graph partition**, then merges → latency grows roughly
  **linearly with the number of datasets/collections** searched (more
  round‑trips).
- **Shared graph filtering:** partition‑filtered Cypher (`WHERE __partition__ =
  ...`) still runs against a graph that **physically holds every dataset’s
  data**. Without a dedicated partition index, a very large shared graph makes
  filtered reads slower than physically isolated graphs would be.
- **Fastest:** pass a specific `dataset_id` (plus `node_set`/app_id).
  **Slowest:** no scope at all (search everything authorized).

Rule of thumb: `latency ≈ per_collection_cost × (collections in scope)` for the
vector side, plus a partition‑filtered graph read whose cost scales with total
shared‑graph size.

---

## 4. Does scoping work for all retrieval strategies?

Mostly yes — with one nuance for graph‑algorithm strategies.

| Strategy family | Backing store | Scoped? |
|---|---|---|
| Vector / chunk RAG (`RAG_COMPLETION`, `CHUNKS`, `SUMMARIES`) | Milvus collections | ✅ physical isolation per dataset |
| Graph RAG (`GRAPH_COMPLETION`, insights) | graph reads via adapter | ✅ filtered by `__partition__` |
| Hybrid (vector seed → graph expansion) | Milvus + graph | ✅ both mechanisms apply |
| Graph **algorithms** (WCC / connected components) | graph algo over whole physical graph | ⚠️ **best‑effort** — see below |

### ⚠️ Nuance: graph‑algorithm reach

Graph algorithms such as `neptune.algo.wcc` run over the **whole physical
graph**; the adapter can only scope the **seed** match, so component‑style
results may include cross‑partition reach. Standard reads (nodes, edges,
neighborhoods, counts) are exact under partitioning; **graph‑algorithm‑based**
retrieval/stats are best‑effort. (Headline node/edge counts remain exact.)

---

## 5. Recommendations

- **Always pass the `dataset_id`** (and `node_set`/app_id where applicable) for
  best latency and clean isolation.
- Treat **no‑dataset search as a cross‑collection fan‑out** — expect latency to
  scale with the number of authorized collections; avoid it on hot paths.
- For graph‑**algorithm** use cases under partitioning, remember results are
  best‑effort across partitions; prefer explicit dataset scoping.
- If cross‑collection search becomes a common, latency‑sensitive pattern,
  consider a partition index / physically separate graphs per tenant, or
  precomputed per‑dataset summaries.

---

## 6. Quick reference

| Question | Answer |
|---|---|
| One graph DB for all collections? | Yes (Neptune) — logical `__partition__` isolation |
| Vectors shared? | No — one Milvus collection per dataset |
| No dataset id → cross‑collection? | Yes — fan‑out across all *authorized* datasets |
| Cross‑collection latency? | Higher — scales ~linearly with #collections |
| Works for RAG? | Yes (Milvus per‑collection) |
| Works for graph‑RAG? | Yes (`__partition__`‑filtered reads) |
| Any exception? | Graph‑algorithm strategies (WCC) are best‑effort across partitions |
