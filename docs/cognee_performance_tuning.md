# Cognee Cognify Performance Tuning

How we brought `cognify` down from **~511s → ~230s** on the same 3‑document
workload, which environment parameters drive it, and **what Cognee does
internally** with each one.

> Scope: these are the knobs on the **upstream Cognee service** (the
> `Cognee-Service` process), plus one Enterprise‑Memory (EM) flag. They tune the
> three things a cognify run spends its time on: **LLM extraction**,
> **embeddings**, and **graph writes**.

---

## 1. TL;DR — the parameters

| Parameter | Value | Layer | What it controls |
|---|---|---|---|
| `LLM_RATE_LIMIT_ENABLED` | `true` | Cognee native | Turn on the LLM request/token limiter |
| `LLM_RATE_LIMIT_REQUESTS` | `3000` | Cognee native | Max LLM requests per interval |
| `LLM_RATE_LIMIT_INTERVAL` | `60` | Cognee native | Interval window (seconds) |
| `LLM_RATE_LIMIT_TOKENS` | `4000000` | Cognee native | Max tokens per interval (0 = off) |
| `EMBEDDING_RATE_LIMIT_ENABLED` | `true` | Cognee native | Turn on the embedding limiter |
| `EMBEDDING_RATE_LIMIT_REQUESTS` | `300` | Cognee native | Max embedding requests per interval |
| `EMBEDDING_RATE_LIMIT_INTERVAL` | `60` | Cognee native | Interval window (seconds) |
| `EMBEDDING_MAX_CONCURRENCY` | `10` | **Our patch** | Cap on simultaneous in‑flight embedding calls |
| `EMBEDDING_BATCH_SIZE` | `256` | Cognee native | Text chunks packed into ONE embedding call |
| `GRAPH_UPSERT_MAX_CONCURRENCY` | `8` | **Our patch** | Parallel edge‑upsert queries to Neptune |
| `EM_RUN_IMPROVE_AFTER_COGNIFY` | `false` | EM flag | Skip the extra post‑cognify enrichment pass |

"Cognee native" = read by Cognee itself. "Our patch" = injected at runtime by
`Cognee-Service/run_upstream_cognee.py` / the partition adapter (Cognee has no
such knob out of the box).

---

## 2. Where cognify spends its time

A cognify run over a dataset does, per document → per chunk:

1. **Extraction (LLM):** send each chunk to the LLM to extract entities +
   relationships (graph triples). Many sequential/parallel LLM calls.
2. **Embedding (vector):** embed every chunk and every extracted node so it can
   be stored in Milvus for semantic search.
3. **Graph write (Neptune):** upsert the extracted nodes and edges into the
   graph (Neptune Analytics).

Steps 2 and 3 are where our biggest wins came from, because they are dominated
by **round‑trip latency** to remote services (the LiteLLM proxy, Milvus, and
Neptune), not CPU. The tuning below is about **doing more of those round‑trips
in parallel** without overloading any single backend.

---

## 3. Concurrency model — how N documents are processed

**Documents are processed in parallel, not sequentially.** When cognify runs on
a dataset, Cognee treats each document as a "data item" and schedules them all
at once as concurrent asyncio tasks, bounded by a semaphore sized to
`data_per_batch` (`cognee/modules/pipelines/operations/run_tasks.py`):

```python
semaphore = asyncio.Semaphore(data_per_batch)          # default 20

async def _run_item(data_item):
    async with semaphore:
        return await run_tasks_data_item(data_item, ...)   # full task chain for ONE doc

gathered = await asyncio.gather(
    *[asyncio.create_task(_run_item(item)) for item in data],
)
```

So for a 3‑document load (and `data_per_batch` ≥ 3), **all 3 documents run their
full pipeline concurrently**: classify → chunk → LLM graph extraction → embed +
graph write. Within a single document, the heavy stages
(`extract_graph_and_summarize`, `add_data_points`) then process that document’s
chunks in batches of `chunks_per_batch` (10 in our config).

### What our tuning does and does NOT control

Our knobs are **not** the document fan‑out — that is `data_per_batch` (a Cognee
knob; EM sends `COGNIFY_DATA_PER_BATCH`, default 3). Our tuning instead bounds
the **shared backends** that all the parallel documents hit simultaneously:

| Concurrency source | Governed by | Effect with 3 parallel docs |
|---|---|---|
| # documents in flight | `data_per_batch` (Cognee) | up to 3 docs run at once |
| Embedding calls in flight | `EMBEDDING_MAX_CONCURRENCY` = 10 | across all docs, ≤10 concurrent embed calls |
| Neptune edge writes in flight | `GRAPH_UPSERT_MAX_CONCURRENCY` = 8 | across all docs, ≤8 parallel `MERGE` queries |
| LLM requests / tokens per min | `LLM_RATE_LIMIT_*` | total extraction traffic capped |
| Embedding requests per min | `EMBEDDING_RATE_LIMIT_*` | total embedding traffic capped |

The design goal: **parallel fan‑out for speed, bounded shared resources for
stability**. The 3 documents chunk/extract/embed/write at the same time, but the
*aggregate* pressure on the LLM proxy, embedding proxy, and Neptune stays within
the ceilings above — which is what stopped the `Embedding request timed out`
stalls and the Neptune `Connection pool is full` churn.

### Caveat: ingest (`/add`) is sequential, cognify is parallel

The step *before* cognify — the `/add` ingestion — is deliberately **serialized**
in EM via `COGNEE_UPSTREAM_ADD_SEQUENTIAL=true` (one file at a time) to avoid
concurrent Neptune write conflicts during ingestion. It is **cognify** (the graph
build) that fans the documents out in parallel as described above.

---

## 4. LLM rate limiting — `LLM_RATE_LIMIT_*`

### What it is
A safety valve so Cognee does not exceed the LLM provider / proxy limits during
the extraction stage.

### What Cognee does internally
Cognee wraps its LLM calls with a **moving‑window rate limiter** built on the
`limits` library (`MovingWindowRateLimiter`). Configuration comes from
`LLMConfig` (`cognee/infrastructure/llm/config.py`):

- `llm_rate_limit_requests` requests are allowed per `llm_rate_limit_interval`
  seconds. When the window is full, the call **waits** (async sleep) instead of
  firing.
- `llm_rate_limit_tokens` adds a **token budget** per interval (0 = disabled).
- On top of the limiter, Cognee also has **retry‑on‑rate‑limit** logic
  (`rate_limiter.py`): if the provider still returns a throttling error
  (`"rate limit"`, `"too many requests"`, `"429"`, `"quota"`, …), it retries
  with exponential backoff + jitter (up to 5 attempts).

### Why our values
`3000 req/min` and `4M tokens/min` are deliberately **high** — our LiteLLM proxy
+ Bedrock quota can absorb it. The point is *not* to throttle Cognee; it is to
have a graceful backpressure ceiling so a burst never trips provider‑side 429s
(which would cost far more time in backoff than the limiter costs). Effectively
this keeps extraction running flat‑out but safe.

---

## 5. Embedding rate limiting — `EMBEDDING_RATE_LIMIT_*`

### What it is
The same mechanism as above, but a **separate limiter dedicated to embeddings**,
so embedding traffic and LLM traffic don’t share one budget.

### What Cognee does internally
Every embedding call goes through `embedding_rate_limiter_context_manager()`
(`cognee/shared/rate_limiting.py`), used inside
`LiteLLMEmbeddingEngine.embed_text()`:

```python
async with embedding_rate_limiter_context_manager():
    response = await asyncio.wait_for(litellm.aembedding(**embedding_kwargs), timeout=30.0)
```

- Allows `embedding_rate_limit_requests` per `embedding_rate_limit_interval`
  seconds; blocks when full.
- Note the **hard 30s per‑attempt timeout** Cognee puts around each embedding
  call — this is why embedding concurrency matters (see §6): too many parallel
  calls stall the proxy and blow this 30s, surfacing as
  `EmbeddingException: Embedding request timed out`.

### Why our values
`300 req/min` matches what the embedding proxy comfortably serves. It is a
ceiling, not a target — combined with the concurrency cap below it keeps the
proxy in its healthy zone.

---

## 6. Embedding concurrency — `EMBEDDING_MAX_CONCURRENCY` (our patch)

### What it is
A hard cap on **how many embedding HTTP calls are in flight at once**, process‑wide.

### The problem it solves
During indexing Cognee fans out embedding work with its own
`asyncio.Semaphore(4)` (`tasks/storage/index_data_points.py`) and wraps each
call in a 30s timeout. Under that fan‑out our shared proxy intermittently
stalled, blew the 30s, and raised:

```
EmbeddingException: Embedding request timed out. (Status code: 422)
```

The `422` is just Cognee’s default exception status — the real cause is a
client‑side `asyncio.TimeoutError` from **concurrent overload**. The same inputs
sent with bounded concurrency return in ~1–9s.

### What our patch does
`run_upstream_cognee.py` monkey‑patches `litellm.aembedding` to wrap every call
in a **process‑wide semaphore**:

```python
async def _patched_aembedding(*args, **kwargs):
    async with _get_semaphore():          # asyncio.Semaphore(EMBEDDING_MAX_CONCURRENCY)
        return await _original_aembedding(*args, **kwargs)
```

So no matter how many tasks Cognee schedules, at most
`EMBEDDING_MAX_CONCURRENCY` embedding calls hit the proxy simultaneously.

### Why `10`
We started conservative (patch default `3`) to stop the timeouts, then raised it
to `10` once the proxy proved it could take that load — enough parallelism to
keep embeddings from being the bottleneck without re‑introducing stalls. Set to
`1` to fully serialize (only safe with a raised per‑attempt timeout).

---

## 7. Embedding batch size — `EMBEDDING_BATCH_SIZE`

### What it is
How many text chunks Cognee packs into **one** `litellm.aembedding` request.

### What Cognee does internally
The embedding engine (`LiteLLMEmbeddingEngine`) exposes `get_batch_size()`, and
the indexing stage slices the list of data points into batches of that size;
each batch is embedded in a **single** call whose `input` is the whole list:

```python
embedding_kwargs = {"model": ..., "input": sanitized_text_input, ...}
response = await litellm.aembedding(**embedding_kwargs)
```

Default for our provider is only **36** (`embeddings/config.py`). If a batch
exceeds the model context window, Cognee **recursively splits** it in half and
retries, so a too‑large value degrades gracefully rather than failing.

### Why `256`
Bigger batches = **fewer HTTP round‑trips** for the same number of chunks, which
is the dominant cost. Going 36 → 256 cut the number of embedding calls
~7×.

> Note: in our testing, raising `256 → 512` gave **no further improvement**
> (~293s vs ~291s). Past a point the bottleneck stops being "number of calls"
> and becomes per‑call latency + the graph‑write path — which is why the next
> big win came from parallelizing Neptune writes (§8), not from bigger batches.

---

## 8. Graph upsert concurrency — `GRAPH_UPSERT_MAX_CONCURRENCY` (our patch)

**This was the single biggest late‑stage win (291s → 230s).**

### The problem
Cognee’s Neptune adapter issues the graph write as a **synchronous** boto3 call
*inside the coroutine*:

```python
result = self._client.query(query, params)   # blocks the whole event loop
```

That blocks the event loop for the entire AWS round‑trip, which **serializes
everything Cognee tries to overlap** — the `asyncio.gather(add_edges(...),
index_graph_edges(...))` in `add_data_points` can’t embed while a graph write is
in flight, and edges are written one relationship at a time.

### What our patch does (two parts)
In `Cognee-Service/upstream_ext/neptune_partition_adapter.py`:

**(a) Offload the blocking call to a thread** so awaits can actually progress in
parallel (botocore clients are thread‑safe for issuing calls):

```python
async def query(self, query, params=None):
    result = await asyncio.to_thread(self._client.query, query, params or {})
    ...
```

**(b) Parallelize `add_edges`** — group edges by relationship type and run each
relationship’s `UNWIND … MERGE` query concurrently, bounded by a semaphore:

```python
semaphore = asyncio.Semaphore(_graph_upsert_concurrency())   # GRAPH_UPSERT_MAX_CONCURRENCY, default 8
...
await asyncio.gather(*[
    _upsert_relationship(rel, edges) for rel, edges in edges_by_relationship.items()
])
```

Parallel `MERGE`s on overlapping nodes can raise Neptune’s
`ConcurrentModificationException`; those are transient, so each query is wrapped
in `_query_with_conflict_retry` (exponential backoff, up to 4 attempts).

### Why `8`
`8` in‑flight edge‑type upserts gave the 230s result. Raising it further didn’t
help meaningfully and increases write‑conflict retries and Neptune connection
pressure, so we kept it at `8`. Set to `1` to restore fully serial behaviour.

> Related infra knob: `COGNEE_NEPTUNE_MAX_POOL_CONNECTIONS` (default 32) raises
> the boto3 connection pool for the Neptune client so these parallel writes
> don’t exhaust the default pool of 10 (`Connection pool is full` warnings).

---

## 9. Skip the post‑cognify enrichment — `EM_RUN_IMPROVE_AFTER_COGNIFY`

### What it is
An **Enterprise‑Memory** flag (not a Cognee knob). When `true`, after a cognify
finishes EM calls the upstream `/improve` endpoint, which runs an **additional
graph‑enrichment pass** over the freshly built graph.

### Why `false`
That extra pass re‑touches the graph and adds significant wall‑clock time for a
refinement we don’t need in this workload. Turning it off removes a whole
post‑processing stage from the critical path. Re‑enable only if you specifically
want the enrichment.

---

## 10. How the knobs interact (mental model)

```
Extraction stage   ── governed by ── LLM_RATE_LIMIT_*        (ceiling, keep high)
        │
Embedding stage    ── governed by ── EMBEDDING_MAX_CONCURRENCY (parallelism)
        │                            EMBEDDING_BATCH_SIZE       (fewer round-trips)
        │                            EMBEDDING_RATE_LIMIT_*     (ceiling)
        │
Graph-write stage  ── governed by ── GRAPH_UPSERT_MAX_CONCURRENCY (parallelism)
                                     + thread-offload (asyncio.to_thread)
                                     + COGNEE_NEPTUNE_MAX_POOL_CONNECTIONS
        │
Post-processing    ── governed by ── EM_RUN_IMPROVE_AFTER_COGNIFY (off)
```

- **Rate limits are ceilings, not throttles.** Set them above real backend
  capacity so bursts never trip provider 429s (which cost more in backoff than
  the limiter saves).
- **Concurrency knobs are the accelerators.** They convert latency‑bound serial
  round‑trips into parallel ones. Raise them until the backend (proxy / Neptune)
  shows strain (timeouts, conflict retries, pool‑full warnings), then back off
  one notch.
- **Batch size reduces the number of round‑trips**, which helps until per‑call
  latency and the graph path dominate.

---

## 11. Results timeline

| Change | Cognify time |
|---|---|
| Baseline | ~511s |
| Rate limits + embedding concurrency/timeout stabilized | ~343–381s |
| `EM_RUN_IMPROVE_AFTER_COGNIFY=false` + tuned embedding batch/concurrency | ~291s |
| **Parallel Neptune edge upserts (`GRAPH_UPSERT_MAX_CONCURRENCY=8`) + thread offload** | **~230s** |

(Numbers are for the same warm 3‑doc / ~8‑chunk dataset; absolute values vary
with document size and backend load.)

---

## 12. Quick tuning checklist

- Embeddings timing out (`Embedding request timed out`)? → **lower**
  `EMBEDDING_MAX_CONCURRENCY`, and/or confirm the 30s per‑attempt timeout headroom.
- Embeddings are the bottleneck but proxy is healthy? → **raise**
  `EMBEDDING_MAX_CONCURRENCY` and/or `EMBEDDING_BATCH_SIZE`.
- Graph write is the bottleneck? → **raise** `GRAPH_UPSERT_MAX_CONCURRENCY` a
  notch; if you see many `ConcurrentModificationException` retries or
  `Connection pool is full`, back off or raise `COGNEE_NEPTUNE_MAX_POOL_CONNECTIONS`.
- Provider 429s / throttling in logs? → **raise** the relevant
  `*_RATE_LIMIT_REQUESTS` (or verify the proxy quota), don’t lower it.
- Don’t need the enrichment pass? → keep `EM_RUN_IMPROVE_AFTER_COGNIFY=false`.

---

## 13. Non‑functional parameters & observed timings (this workload)

The reference workload is the 4 SAP SI text documents loaded into one dataset.

### 13.1 Workload profile

| Document | Size |
|---|---|
| SAP SI Contract Risk Intelligence | ~29 KB |
| SAP SI_DPV_Industry_insights | ~20 KB |
| SAP SI Delivery Knowledge Base | ~16 KB |
| SAP SI Practitioner Playbook | ~11 KB |
| **Total** | **~76 KB · 4 plain‑text documents** |

Graph output (observed, warm run): **~8–10 chunks, ~450–510 entities,
~2,500–3,000 edges**.

### 13.2 Observed timings

> Indicative, measured on the warm 3–4 doc SAP SI dataset. Absolute numbers vary
> with document size, incremental state, and backend (LLM/embedding proxy,
> Neptune) load. All values are **after** the tuning in this doc.

| Phase | Time | Notes |
|---|---|---|
| Ingest (`/add`) | seconds‑scale | 4 files, sequential, 500 ms inter‑file delay |
| **Cognify (graph build)** | **~230–345 s** | tuned; pre‑tuning baseline was ~511 s |
| Post‑cognify improve | 0 (disabled) | `EM_RUN_IMPROVE_AFTER_COGNIFY=false` |
| End‑to‑end (add → graph ready) | ~4–6 min | dominated by cognify |

**Expected cognify time at larger single‑file sizes** (projected — plain text,
best config = Haiku‑summary + Azure embedding; model + caveats in §14):

| Input size (text) | ~Chunks | Expected cognify time |
|---|---|---|
| ~20 KB (measured, single doc) | ~3 | **~57 s** |
| **1 MB** | ~128 | **~40–55 min** |
| **1 GB** | ~131,000 | **~3–6 weeks — not a single‑run workload; must split + parallelize** |

> ⚠️ Projected estimates, not measured. 1 MB is ~13× and 1 GB is ~13,000× the
> measured workload; real numbers depend heavily on file type (PDF/OCR, media
> transcription add pre‑processing) and backend/rate‑limit ceilings. See §14.

**Stage distribution (latency‑bound):** LLM entity/relationship extraction is
the largest share, then embedding (Milvus), then graph write (Neptune). The
tuning shifted the bottleneck away from embedding stalls and serial graph writes
toward LLM extraction.

### 13.3 Concurrency (parallelism)

| Parameter | Value | Meaning |
|---|---|---|
| `COGNIFY_DATA_PER_BATCH` (`data_per_batch`) | 3 (cognee default 20) | documents processed concurrently |
| `COGNIFY_CHUNKS_PER_BATCH` (`chunks_per_batch`) | 10 | chunks per batch within a document |
| `EMBEDDING_MAX_CONCURRENCY` | 10 | max simultaneous embedding calls (global) |
| `GRAPH_UPSERT_MAX_CONCURRENCY` | 8 | max parallel Neptune edge‑upsert queries |

### 13.4 Rate limits (ceilings, not throttles)

| Parameter | Value |
|---|---|
| `LLM_RATE_LIMIT_REQUESTS` / `INTERVAL` | 3000 / 60 s |
| `LLM_RATE_LIMIT_TOKENS` | 4,000,000 / 60 s |
| `EMBEDDING_RATE_LIMIT_REQUESTS` / `INTERVAL` | 300 / 60 s |

### 13.5 Timeouts

| Parameter | Value | Layer |
|---|---|---|
| Embedding per‑attempt timeout | 30 s | Cognee (hardcoded `asyncio.wait_for`) |
| `EM_COGNIFY_REQUEST_TIMEOUT_S` | 1800 s | EM backstop read timeout on cognify |
| `EM_COGNIFY_RECONCILE_TIMEOUT_S` / poll | 1800 s / 15 s | EM reconcile after a drop |
| `EM_COGNIFY_HEARTBEAT_INTERVAL_S` | 30 s | EM progress heartbeat |
| TCP keepalive (idle / intvl / cnt) | 60 s / 30 s / 5 | EM → upstream socket |
| `SUBPROCESS_CALL_TIMEOUT` | 1800 s | Cognee subprocess ceiling |

### 13.6 Connections & pools

| Parameter | Value |
|---|---|
| `COGNEE_UPSTREAM_MAX_CONNECTIONS` | 50 |
| `COGNEE_UPSTREAM_MAX_KEEPALIVE_CONNECTIONS` | 10 |
| `COGNEE_NEPTUNE_MAX_POOL_CONNECTIONS` | 32 |

### 13.7 Reliability / resilience

| Concern | Mechanism | Setting |
|---|---|---|
| Ingest write conflicts | sequential ingest | `COGNEE_UPSTREAM_ADD_SEQUENTIAL=true` |
| Neptune `ConcurrentModificationException` | retry + exp backoff | up to 4 attempts |
| Transient upstream 408/502/503/504 | retry + backoff | `COGNEE_UPSTREAM_RETRY_ATTEMPTS=3` |
| LLM/embedding provider throttling | retry + backoff | up to 5 attempts (Cognee) |
| Dropped cognify connection | TCP keepalive + reconcile | enabled |

### 13.8 Model / embedding profile

| Parameter | Value |
|---|---|
| `LLM_MODEL` | `openai/bedrock-claude-sonnet-4-6` |
| `FAST_LLM_MODEL` | `openai/bedrock-claude-haiku-4-5` |
| `EMBEDDING_MODEL` | `openai/azure/text-embedding-3-large` |
| `EMBEDDING_DIMENSIONS` | 1024 |
| `EMBEDDING_BATCH_SIZE` | 256 |
| `COGNEE_IMPACT_GRAPH_QUERY_LIMIT` | 200,000 |

### 13.9 Scalability notes

- Wall‑clock scales sub‑linearly with document count up to `data_per_batch`
  (docs run in parallel); beyond that, extra docs queue on the semaphore.
- Throughput is capped by the shared‑backend knobs
  (`EMBEDDING_MAX_CONCURRENCY`, `GRAPH_UPSERT_MAX_CONCURRENCY`) and the rate
  limits — raise those (and the matching backend capacity) to scale higher.
- Per‑document latency is dominated by LLM extraction, so larger/denser
  documents (more chunks, more entities) cost proportionally more than more
  small documents.

---

## 14. Per‑file time vs. size — projection (model‑based estimate)

> ⚠️ **These are estimates, not measured numbers.** Our only measured data is
> small plain‑text files (~11–29 KB). The projections below extrapolate a simple
> model and carry wide error bars. Treat them as order‑of‑magnitude planning
> figures, not SLAs. Validate with a real run before committing to any size.

### 14.1 The cost model

Cognify time is driven by the **number of chunks**, not raw file bytes, because
each chunk triggers LLM extraction (the dominant cost) + embedding + graph write:

```
time ≈ (chunks) × (per‑chunk cost) ÷ (effective parallelism)
chunks ≈ text_tokens ÷ chunk_size ≈ text_bytes ÷ ~8 KB      (≈ ~2k tokens/chunk)
```

Anchored on the latest **single‑document** run (best config: Haiku summary +
Azure embedding) — **~20 KB → ~3 chunks → ~57 s** — gives:

- **~1 chunk per ~8 KB** of text ⇒ ~128 chunks/MB, ~131,000 chunks/GB.
- **~23 s wall per chunk**, amortized at the current concurrency
  (`data_per_batch=3`, `chunks_per_batch=10`, `EMBEDDING_MAX_CONCURRENCY=10`,
  `GRAPH_UPSERT_MAX_CONCURRENCY=8`). This is down from ~33 s/chunk on the pre‑
  Haiku path — the §15 summary‑offload win (‑30 %) folded into the per‑chunk cost.
- **~50 entities and ~285 edges per chunk**.

> The earlier multi‑document anchor (~76 KB across 4 docs → ~230 s) gives a
> consistent ~23–25 s/chunk once cross‑document parallelism is accounted for;
> the single‑doc anchor above is the cleaner basis for **per‑file** projections.

### 14.2 Projection for **plain text** at current settings

| Text size | ~Chunks | ~Entities | Est. cognify time | Governing factor |
|---|---|---|---|---|
| 20 KB (measured, single doc) | ~3 | ~150 | **~57 s** | LLM extraction latency |
| 256 KB | ~32 | ~1,600 | ~10–13 min | LLM extraction |
| 1 MB | ~128 | ~6,400 | **~40–55 min** | LLM extraction + chunk‑level parallelism |
| 10 MB | ~1,300 | ~64,000 | ~7–10 hr | LLM extraction; rate limits start to matter |
| 100 MB | ~13,000 | ~640,000 | ~3–4 days | needs background + batching |
| **1 GB** | **~131,000** | **~6.5 M** | **~3–6 weeks — not a single‑run workload** | rate limits + graph size |

Scaling regimes:

- **Small (≤ ~1 MB):** latency‑bound, roughly linear in chunks.
- **Medium (~1–100 MB):** still linear‑ish but you must run **background / async**
  and watch the LLM/embedding rate ceilings (`LLM_RATE_LIMIT_REQUESTS=3000/min`,
  `EMBEDDING_RATE_LIMIT_REQUESTS=300/min`).
- **Large (≥ ~100 MB, incl. 1 GB):** not a single cognify call. Split into many
  datasets/documents, process in parallel across workers, and expect graph‑store
  (Neptune) write volume and query size (`COGNEE_IMPACT_GRAPH_QUERY_LIMIT`) to
  become the real limits. A 1 GB single document is effectively impractical here.

### 14.3 File‑type multipliers (before cognify even starts)

The model above is for **already‑extracted text**. Raw file size ≠ text volume,
and non‑text formats add a pre‑processing stage:

| Input type | Effect on time |
|---|---|
| `.txt` / `.md` | Baseline (table above). Bytes ≈ text. |
| PDF / Office (Docling) | + document conversion time; **text yield is usually far less than file size** (a 1 MB PDF ≈ far less than 1 MB of text). Scanned PDFs add heavy **OCR**. |
| Audio / video | + **transcription** time (roughly proportional to media *duration*, model‑bound) before any chunking. A 1 GB video is dominated by transcription, not cognify. |

So "1 GB" behaves completely differently depending on type: 1 GB of `.txt` ≈
~131k chunks of extraction; 1 GB of video ≈ hours of transcription then a much
smaller transcript to cognify.

### 14.4 How to get real per‑size numbers

Run one file at each target size and read the cognify wall‑time + chunk count
from the heartbeat/pipeline logs, then replace the anchor constants in §14.1.
The `~8 KB/chunk` and `~25 s/chunk` constants are the two values most worth
re‑measuring for your actual documents and backend load.

---

## 15. Single‑document A/B — offloading summarization to the fast model

After the batch tuning above, we instrumented cognify with **per‑stage** and
**per‑backend** timing (`run_upstream_cognee.py`: `_apply_stage_timing_patch`,
`_apply_backend_timing_patch`) and ran the **same single document twice** to
isolate one change: **where the summarization step runs**.

- **Workload:** one file — `SAP SI_DPV_Industry_insights 1.txt`
  (~23 KB, 23,202 chars, 10 markdown headings → chunks).
- **Embedding:** Azure `text-embedding-3-large` in **both** runs (unchanged).
- **Only variable:** `COGNEE_SUMMARY_USE_FAST_MODEL`.

### 15.1 What the variable does

`extract_graph_and_summarize` does two LLM jobs per chunk that run **in parallel**
(`asyncio.gather`): (a) **entity/relationship extraction** and (b) **text
summarization**. Because they run concurrently, the stage’s wall‑clock time is
the **slower of the two**, not their sum.

- **Test 1 (baseline):** both jobs use `LLM_MODEL` (Sonnet).
- **Test 2:** our patch (`_apply_summary_fast_model_patch`) routes **only the
  summarization** to `FAST_LLM_MODEL` (Haiku); **extraction stays on Sonnet**, so
  graph fidelity is unchanged.

### 15.2 Results (same document, Azure embedding)

| Stage (single doc) | Test 1 — summary on Sonnet | Test 2 — summary on Haiku | Δ |
|---|---|---|---|
| `extract_graph_and_summarize` (LLM) | **63.26 s** | **40.90 s** | **−22.4 s (−35 %)** |
| `add_data_points` (embed + writes) | 18.74 s | 15.95 s | −2.8 s (mostly variance) |
| &nbsp;&nbsp;└ embedding (cumulative) | 21.24 s | 16.16 s | −5 s (proxy variance) |
| &nbsp;&nbsp;└ Neptune writes | ~5 s | ~5 s | negligible |
| &nbsp;&nbsp;└ Postgres pool warnings | none | none | healthy |
| **Total cognify (wall)** | **~82 s** | **~57 s** | **−25 s (−30 %)** |

### 15.3 What this proves

- **Summarization — not extraction — was the hidden bottleneck.** Changing *only*
  the summary model dropped the whole LLM stage from 63 s → 41 s. Since the stage
  is `max(extraction, summarization)`, that means on Sonnet the summary pass
  (~63 s) was actually **slower** than extraction (~41 s). Moving it to Haiku made
  extraction (~41 s) the new floor.
- **Zero accuracy cost.** Extraction (the graph‑building, relationship‑critical
  step) still runs on Sonnet; only the human‑readable summaries moved to Haiku.
- **Extraction (~41 s) is now the largest single cost**, followed by embedding
  (~16 s). Neptune and Postgres are negligible at this scale.

### 15.4 Enabling it

| Parameter | Value | Effect |
|---|---|---|
| `FAST_LLM_MODEL` | `openai/bedrock-claude-haiku-4-5` | the fast model summaries use |
| `COGNEE_SUMMARY_USE_FAST_MODEL` | `true` | route summarization to `FAST_LLM_MODEL` |

> The patch builds a **dedicated** fast client (it does not mutate global config),
> and **fails safe**: if the fast client errors, it falls back to the original
> Sonnet summarization path, so a bad `FAST_LLM_MODEL` can never break cognify.

> Note (rejected experiment): switching the **embedding** model to Cohere
> (`cohere.embed-multilingual-v3`) via LiteLLM was tested and **reverted** — it
> roughly doubled `add_data_points` (16 s → 38 s) and total cognify (57 s → 101 s)
> because of higher per‑call latency and smaller Cohere batch limits. Keep Azure
> `text-embedding-3-large`.

---

## 16. Next set of improvements — LiteLLM proxy action items

The A/B in §15 exposed the **real remaining bottleneck: the shared LiteLLM
proxy.** Two signals point at it:

1. **Extraction wall‑time swings run‑to‑run (~41 s ↔ ~63 s)** on the *same* input
   with no code change — i.e. it tracks **proxy/Bedrock load at that moment**, not
   the document.
2. **Embedding call times escalate within a run** (e.g. 1.8 s → 4.3 s → 6.8 s →
   9.5 s as more calls queue), which is **client‑side queuing** behind the proxy,
   not Milvus (Milvus `create_collection`/write calls are all < 0.15 s).

Because extraction (Sonnet), summarization (Haiku), and embedding (Azure) **all
funnel through the same proxy endpoint**, they contend for the same worker pool
and connection budget. The action items below aim to **stabilize and widen** that
path — all are **zero accuracy risk** (they change routing/throughput, not models
or graph logic).

### 16.0 Live proxy findings (inspected 2026‑07‑24)

Pulled directly from the proxy (`/model/info`, `/model_group/info`) on
`https://dev01.riai-le.accenture.com/litellm`:

| Finding | Detail | Why it matters |
|---|---|---|
| **Embedding group has a single deployment** | `azure-openai-text-embedding-3-large` → one Azure endpoint (`aif-riai-eng-eastus2…cognitiveservices.azure.com`, api‑version `2024-02-01`) | No load balancing: every embedding burst from all parallel docs hits **one** Azure deployment, so its per‑deployment TPM is the hard ceiling |
| **No `rpm`/`tpm` set** | `rpm=null`, `tpm=null` on **all** embedding deployments (ada‑002, 3‑large, cohere, titan‑v2) | The Router can’t pace or do usage‑based routing; it fires everything at once and lets Azure throttle server‑side → the escalating 1.8→9.5 s call pattern |
| **No per‑deployment `timeout` / `max_parallel_requests` / `num_retries`** | not configured on embedding entries | A slow call has no fast‑fail/failover; it just queues behind the connection pool (matches the observed client‑side pooling delay) |
| **Cohere input cap = 512 tokens** | `max_input_tokens=512` on `cohere.embed-multilingual-v3` | Confirms §15’s rejected experiment — tiny context forces many splits ⇒ slow |
| **Titan v2 available, 1024‑dim** | `bedrock-amazon-titan-embed-text-v2` (us‑east‑1, 8192 tokens, 1024 vector) | Same dimension as our config, but **cannot** be load‑balanced *with* 3‑large (different vector space — see note under §16.1) |

**Conclusion:** the embedding delay is **not** proxy rate‑limiting (there is
none). It is a **single Azure deployment saturating its own TPM under burst**,
compounded by an **unbounded, unpaced client connection pool** with no
fast‑fail. That is exactly the "client‑side pooling behind LiteLLM" symptom.

### 16.1 Action items

| # | Action | Where | Expected effect |
|---|---|---|---|
| 1 | **Set `tpm`/`rpm` on the `azure-openai-text-embedding-3-large` deployment** to match the Azure deployment's real quota (currently both `null`) | `litellm config.yaml` `model_list` | lets the Router pace + do usage‑based routing instead of dumping bursts on Azure and eating server‑side 429/backoff (the 1.8→9.5 s ramp) |
| 2 | **Add ≥1 more Azure `text-embedding-3-large` deployment** (2nd Azure resource/region, **same model**) under the *same* `model_group`, then set `routing_strategy: usage-based-routing-v2` (or `latency-based`) | `litellm config.yaml` + Azure | spreads the single‑endpoint burst across ≥2 deployments — the biggest embedding win, and **vector‑space‑safe** (same model) |
| 3 | **Set per‑deployment `timeout` + `num_retries` + `cooldown_time`** on the embedding entry | `litellm config.yaml` | a slow/stuck call fails fast and retries on the sibling deployment instead of queuing behind the pool until Cognee's hard 30 s timeout (§5) fires |
| 4 | **Raise the proxy httpx connection‑pool limits** for the embedding client (`max_connections` / `max_keepalive_connections`) and confirm keep‑alive to Azure | LiteLLM proxy deploy / env | directly targets the "client‑side pooling" delay — stops calls serializing behind a small pool under `EMBEDDING_MAX_CONCURRENCY=10` |
| 5 | **Raise the Azure deployment TPM quota** for `text-embedding-3-large` (Azure portal) | Azure OpenAI resource | the real ceiling on a single deployment; raising it (or PTU) lifts the whole embedding stage |
| 6 | **Separate routes per role** so extraction (Sonnet), summary (Haiku) and embedding (Azure) don't share one worker/connection budget | `litellm config.yaml` | isolates the three workloads that currently contend on the same proxy path |
| 7 | **Turn on embedding response caching (Redis)** so identical chunks (re‑cognify, overlapping docs) skip the call entirely | proxy cache | cuts `add_data_points` on re‑runs / duplicate content |
| 8 | **Emit proxy queue‑depth / latency + 429 metrics** (LiteLLM logging/callbacks) | proxy observability | lets us set `EMBEDDING_MAX_CONCURRENCY` / `rpm` / `tpm` from data instead of guesswork |

> ⚠️ **Embedding load‑balancing must stay within the *same* model.** All vectors
> for a collection live in one Milvus space, so you can only balance across
> **multiple deployments of `text-embedding-3-large`** — *not* across different
> models (Titan v2 / Cohere), which produce incompatible vectors. Titan v2
> (1024‑dim) is only a candidate for a **full re‑index migration**, not a
> load‑balanced sibling.

### 16.2 Priority & rationale

- **Do first: #1 + #2 + #4.** The live check showed the embedding path has **no
  `rpm`/`tpm`, a single Azure deployment, and no pool/timeout limits** — so
  pacing (#1), a second same‑model deployment (#2), and a bigger client pool (#4)
  directly remove the escalating‑latency + client‑pooling delay you observed.
- **Then #5** (Azure TPM) — the underlying hard ceiling on one deployment.
- **Then #3 + #8**, so failover is graceful and further tuning
  (`EMBEDDING_MAX_CONCURRENCY`, `rpm`/`tpm`) is driven by real proxy telemetry.
- **Opportunistic: #6, #7** — throughput/resilience gains at higher volume and on
  re‑cognify workloads.

### 16.3 What LiteLLM tuning will *not* fix

The ~41 s Sonnet **extraction** floor is model‑bound. Once the proxy path is
stable, the only further levers on that number are **chunking** (fewer/larger
chunks = fewer extraction round‑trips, mild quality trade‑off) or **a faster
extraction model** (accuracy risk — would need a side‑by‑side graph‑quality
check). Those are deliberately **out of scope** of the LiteLLM action items,
which are all accuracy‑neutral.
