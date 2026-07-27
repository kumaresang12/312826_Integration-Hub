# Cognee Cognify — Local Stage-Timing Benchmark Runs

Incremental, apples-to-apples benchmark of **cognify** (single- and
multi-document) on the **local** stack, decomposed with the stage / substage /
backend timing patches in `Cognee-Service/run_upstream_cognee.py`. Each new
configuration adds **one row** to the results table (§3) and, where useful, a
per-case breakdown (§4 = Case 1 single-doc, §5 = Case 1b 4-doc, §6 = Case 3
Titan single-doc, §7 = Case 2 Azure @1024 single-doc, §8 = Case P tuned prompt,
§9 = Case LS lean schema).

> How the numbers are produced: the launcher logs to the `cognee.stage_timing`
> logger —
> * `[stage-timing] stage=… call=…` — per pipeline stage (classify, parse+chunk,
>   `extract_graph_and_summarize`, `add_data_points`), sequential ⇒ they **sum to
>   the total** cognify wall.
> * `[substage-timing] step=… call=… max=…` — internals of
>   `extract_graph_and_summarize`. Chunks run concurrently (`asyncio.gather`), so
>   the **critical path ≈ `max`**, not the cumulative sum.
> * `[backend-timing] op=… call=…` — per-backend (Neptune / Milvus) call time.
>
> Toggle with `COGNEE_STAGE_TIMING` / `COGNEE_SUBSTAGE_TIMING`. Summarization is
> offloaded to `FAST_LLM_MODEL` when `COGNEE_SUMMARY_USE_FAST_MODEL=true`.

---

## 1. Environment (local)

| Layer | Value |
|---|---|
| Runtime | Local Windows, launched from `C:\Projects\Reinv.AI\cognee` (`python … run_upstream_cognee.py`) |
| Extraction LLM | `openai/bedrock-claude-sonnet-4-6` (Sonnet) |
| Summarization LLM | `openai/bedrock-claude-haiku-4-5` (Haiku) via `FAST_LLM_MODEL` |
| Embedding | `openai/azure/text-embedding-3-large` @ **3072 dim**, via LiteLLM proxy |
| Vector store | Milvus (gRPC, `localhost:19530`) — **local** |
| Graph store | Neptune Analytics `g-hompdlf7y0` (`us-east-1`) — **remote from the laptop** |
| Concurrency | `EMBEDDING_MAX_CONCURRENCY=10`, `EMBEDDING_BATCH_SIZE=256`, `GRAPH_UPSERT_MAX_CONCURRENCY=8` |

> ⚠️ **Local ≠ cloud.** Two things inflate every local number versus the cloud
> UAT run in `cognee_performance_tuning.md` (§15, 20 KB → ~57 s):
> 1. **Neptune is remote** — 56 graph round-trips from a laptop to `us-east-1`
>    (each 0.25–9.7 s; §4). In the cloud the graph is co-located.
> 2. **Embeddings are 3072-dim locally** (vs 1024 in the cloud config) — ~3× the
>    vector payload to embed, ship and index.
> Treat this doc as a **relative** comparison *between local cases*, not as a
> cloud latency prediction.

---

## 2. Cases run so far

| Case | Embedding (model @ dim) | Summarization | Extraction | Doc | Status |
|---|---|---|---|---|---|
| **1** | Azure `text-embedding-3-large` @ 3072 | Haiku (`FAST_LLM_MODEL`) | Sonnet 4-6 | SAP industry insights, ~20 KB `.txt` | ✅ done |
| **1b** | Azure `text-embedding-3-large` @ 3072 | Haiku (`FAST_LLM_MODEL`) | Sonnet 4-6 | **4 SAP `.txt` files (~20 KB each), one dataset** | ✅ done |
| **2** | *Azure 3-large @ **1024*** | Haiku | Sonnet 4-6 | same doc — fresh dataset (`test11024`) | ✅ done |
| **3** | **Titan v2 @ 1024** (`bedrock-amazon-titan-embed-text-v2`) | Haiku (`FAST_LLM_MODEL`) | Sonnet 4-6 | same SAP DPV doc, ~20 KB `.txt` | ✅ done |
| 4 | Azure 3-large @ 3072 | **Sonnet (no fast model)** | Sonnet 4-6 | same doc | ⬜ planned |
| **P** | Azure 3-large @ 1024 | Haiku | **Sonnet 4-6 + tuned `GRAPH_PROMPT_PATH`** | same doc — fresh dataset (`test1graphcustom`) | ✅ done |
| **LS** | Azure 3-large @ 1024 | Haiku | **Sonnet 4-6 + lean schema (`COGNEE_LEAN_GRAPH_SCHEMA`, drop `Node.description`)** | same doc — fresh dataset (`testleanschema1`) | ✅ done |

---

## 3. Results (one row per case)

All times in seconds. `extract+summarize` and `add_data_points` are the two
dominant stages; `classify` + `parse/chunk` are together < 0.1 s and omitted.

| Case | Doc | Chunks | Entities | Edges | extract+summarize | add_data_points | **Total cognify** | Notes |
|---|---|---|---|---|---|---|---|---|
| **1** | 20 KB txt | 3 | 133 | 172 | **74.4 s** | **56.1 s** | **~131 s** | remote Neptune + 3072-dim; extraction-bound then embedding-bound |
| **1b** | 4× ~20 KB txt (1 dataset) | 10 | ~500* | ~1,000* | 379 s cum / 129 s max | 294 s cum / 83 s max | **~207 s** | 4 docs concurrent; ~1.6× wall for 4× work; Neptune pool-full (size 10) + LLM proxy contention |
| **2** | 20 KB txt (Azure **@1024**) | 3 | 141 | 175 | **72.7 s** | **45.4 s** | **~119 s** | @1024 barely helps: `embed_cumulative` **~53 s = same as Case 1 @3072**. add_data_points −19 % is Milvus/proxy noise, not vector width. Embedding is **round-trip-bound, not payload-bound** at this volume |
| **3** | 20 KB txt (Titan @1024) | 3 | 138 | 197 | **107.0 s** | **177.1 s** | **~284 s** | **~2.2× slower than Case 1** — Titan v2 has **no batch embedding** (1 text/Bedrock call), so `add_data_points` embed = 151 s. Extract bump is Sonnet proxy noise, not the model |
| 4 | | | | | | | | |
| **P** | 20 KB txt (@1024 + **tuned prompt**) | 3 | 107 | 149 | **44.0 s** | 46.3 s | **~91 s** | **best result so far.** Tuned `GRAPH_PROMPT_PATH` cut extraction **−39 %** (72.7→44.0 s) & total **−23 %** (119→91 s). Graph leaner (141→107 entities) **but intact** — edges present in DB (`add_edges` 10.6 s, 149 EdgeType, big chunk 53 nodes/162 edges). The viz "15 entities/1 edge" was a scoped-render artifact ("0 docs/0 chunks" in same panel) |
| **DP** | 20 KB txt (P + **parallel add_points + pool 50**) | 3 | 101 | 159 | 134.3 s | 44.7 s | **~180 s** | ⚠️ **NOISY SAMPLE — discard for DP comparison.** Infra-slow window: one `relationship_extraction` chunk **129.5 s** (vs 38 s Case P; pure Sonnet-proxy variance) + Neptune 5–6 s/query all session. **Patches verified working:** zero pool-full warnings (pool 50 ✓), graph intact, `add_data_points` flat at 44.7 s. Re-run for a clean DP number |
| **DP-multi** | 4× ~20 KB txt (DP settings) | | | | | | | *running* — the real target: pool 50 should kill the Case 1b `pool size: 10` thrash; parallel add_points + overlap should help most under concurrency |
| **LS** | 20 KB txt (@1024 + **lean schema**) | 3 | ~201 | ~236 | **87.6 s** | 47.7 s | **~136 s** | ⚠️ **NULL/NEGATIVE — don't use.** Dropping `Node.description` did NOT cut tokens; the model emitted **more** items instead (big chunk **105 nodes/340 edges** vs 65/212 stock, 53/162 tuned). Extraction **72.7→87.6 s**, graph denser (141→201 entities), `embed_cumulative` 53→87 s, `add_edges` 4.7→18.3 s. Clean run (no Bedrock tool errors / fallbacks); slow Neptune window (~7.8 s/query) added noise. Latency ∝ **item count**, not the description field. Reverted |

---

## 4. Case 1 — detailed breakdown

**Config:** Azure `text-embedding-3-large` @ 3072-dim · summaries on Haiku ·
extraction on Sonnet 4-6 · 1 document (~20 KB, `SAP SI_DPV_Industry_insights`)
· 3 chunks · 133 entities · 172 relationship edge-types.
**Pipeline wall:** 16:19:16.87 → 16:21:27.99 = **131.1 s**.

### 4.1 Full stage + substage breakdown (single table)

One consolidated view of the whole cognify. Indentation = nesting
(`stage → substep → backend component`). **Critical-path wall** is the time on
the actual timeline; **Cumulative** is the summed time across concurrent calls
(≥ wall when work overlaps). Stages are sequential, so the **stage rows sum to
the total**.

| Level | Stage / sub-step / component | Critical-path wall | Cumulative | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | 0.00 s | — | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.02 s | — | trivial for text |
| **Stage** | **`extract_graph_and_summarize`** | **74.38 s** | — | 57 % of total; gather(graph, summary) |
| ├ branch | `graph_branch` (= extraction + integrate) | 74.36 s | — | the critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **~60.4 s** | 161.2 s /3 chunks | 3 concurrent: 42.2 / 58.6 / 60.4 s ⇒ wall ≈ slowest |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 13.95 s | — | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 9.68 s | — | remote graph round-trips |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 4.16 s | — | 133 "no close match" ontology checks |
| └ branch | `summary_branch` (Haiku, **parallel**) | 9.42 s | — | hidden under the 74 s graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **56.11 s** | — | 43 % of total; embedding-dominated |
| ├ component | Embedding (Azure 3-large @ 3072-dim) | — | ~51 s | `embed_cumulative` 2.0 → 53.2 s; ~91 % of stage |
| ├ component | Milvus `create_data_points` (all collections) | — | 73.27 s | overlapped; **includes** the embed call |
| │&nbsp;&nbsp;├ | `Entity_name` (133 pts) | — | 23.81 s | biggest single write |
| │&nbsp;&nbsp;├ | `EntityType_name` (14 pts) | — | 16.58 s | |
| │&nbsp;&nbsp;├ | `EdgeType_relationship_name` (172 pts) | — | 11.77 s | |
| │&nbsp;&nbsp;├ | `DocumentChunk_text` (3 pts) | — | 8.82 s | |
| │&nbsp;&nbsp;├ | `TextDocument_name` (1 pt) | — | 6.94 s | |
| │&nbsp;&nbsp;└ | `TextSummary_text` (3 pts) | — | 5.35 s | |
| ├ component | Neptune `add_nodes` | 9.75 s | — | 1 batched call |
| ├ component | Neptune `add_edges` | 4.07 s | — | 1 batched call |
| └ component | Milvus `create_collection` (×6) | 2.11 s | — | one-time per collection |
| *(cross-cutting)* | Neptune `query` (whole run, 56 calls) | — | 52.6 s | 0.25–9.7 s each — **remote latency tax** |
| **TOTAL** | **cognify pipeline** | **~131 s** | — | classify + chunk + extract+summarize + add_data_points |

**Takeaway:** offloading summaries to Haiku costs **0 s on the critical path**
here (9.4 s of Haiku is shorter than the 60 s Sonnet extraction it runs beside).
The extraction floor is model-bound; `add_data_points` is embedding-bound.

### 4.2 Case 1 conclusions

1. **Two bottlenecks, in order:** ① Sonnet relationship extraction (~60 s,
   model-bound), ② Azure embedding at 3072-dim (~51 s, payload-bound).
2. **Haiku summary offload is working and is free** — parallel and shorter than
   extraction, so it doesn't extend the critical path.
3. **Remote Neptune is a real local-only tax** — 52.6 s cumulative across 56
   round-trips to `us-east-1`; this largely disappears when co-located in cloud.
4. ~~**3072-dim embeddings are ~3× heavier than the cloud's 1024** — Case 2 (drop
   to 1024) should cut a big slice off `add_data_points`.~~ **Refuted by Case 2
   (§7):** at 1024 dims `embed_cumulative` stayed ~53 s. Embedding here is
   round-trip-bound, not payload-bound, so vector width isn't the lever.

---

## 5. Case 1b — 4 files, same settings (multi-document)

**Config:** identical to Case 1 (Azure 3072-dim · Haiku summaries · Sonnet 4-6
extraction), but **4 `.txt` files** (`Contract Risk Intelligence`, `Delivery
Knowledge Base`, `Practitioner Playbook`, `DPV Industry Insights`, ~20 KB each)
loaded into **one dataset** (`test2multifile`) and cognified together via
`/api/v1/cognify/routed` (`documents=4 vector_graph=4`).
**Pipeline wall:** 16:33:02.6 → 16:36:29.2 = **~206.6 s** for all 4 docs.
Chunks: **10** total. Graph: several hundred entities / ~1,000 edge-types
(the Contract-Risk doc alone hit the **256-row Milvus batch cap twice** on
`Entity_name` — hundreds of `contract 99404…` entities).

> **Read this table differently from Case 1.** The 4 documents run
> **concurrently** (their pipelines all start within 0.7 s of each other), so
> the stage rows **do NOT sum to the wall** — they overlap. The primary column
> here is **Cumulative (summed over all 4 docs)**; **Max single** is the
> largest individual call. The real wall (~207 s) is far below the cumulative
> sum (379 + 294 = 673 s), which is the whole point: concurrency hides most of
> it.

### 5.1 Full stage + substage breakdown (single table)

| Level | Stage / sub-step / component | Cumulative (4 docs) | Max single | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | ~0 s | 0.00 s | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.39 s | 0.13 s | 10 chunks across 4 docs |
| **Stage** | **`extract_graph_and_summarize`** | **379.2 s** | **129.5 s** | per-doc wall 53.7 / 87.0 / 109.0 / 129.5 s — grows as docs pile on |
| ├ branch | `graph_branch` (extraction + integrate) | 379.1 s | 129.5 s | the per-doc critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **666.3 s** | **120.0 s** | 10 chunks; per-chunk **ballooned 32 s → 120 s** under LLM-proxy contention (chunks overlap, so this ≫ wall) |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 24.6 s | 7.9 s | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 24.0 s | 7.8 s | remote graph round-trips |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 0.49 s | 0.29 s | trivial |
| └ branch | `summary_branch` (Haiku, **parallel**) | 38.7 s | 12.8 s | still hidden under the graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **293.6 s** | **83.2 s** | per-doc wall 75.4 / 59.9 / 83.2 / 75.0 s; embedding + graph-write bound |
| ├ component | Embedding (Azure 3-large @ 3072-dim) | ~324 s | — | `embed_cumulative` ends at 324 s |
| ├ component | Milvus `create_data_points` (26 calls) | 412.8 s | 53.1 s | `Entity_name` 256-row batches up to **53 s** each |
| ├ component | Neptune `add_edges` (4 calls) | 75.6 s | 26.5 s | batched per doc |
| ├ component | Neptune `add_nodes` (4 calls) | 14.1 s | 2.8 s | batched per doc |
| └ component | Milvus `create_collection` (×6) | 0.35 s | 0.09 s | one-time |
| *(cross-cutting)* | Neptune `query` (whole run, **165 calls**) | **595 s** | **8.4 s** | latency climbs as the **connection pool (size 10) saturates** |
| **TOTAL** | **cognify wall (4 docs concurrent)** | — | — | **~207 s** — stages overlap, so they do **not** sum |

### 5.2 Case 1b conclusions

1. **This is a throughput story, not a latency story.** 4 docs finished in
   **~207 s** vs **~131 s** for a single doc — **≈1.6× the wall for 4× the
   work**, i.e. concurrency buys ~2.5× effective throughput. It is *not* linear:
   contention caps the speed-up.
2. **Two contention points surfaced only under multi-doc load:**
   - **LLM proxy** — per-chunk Sonnet `relationship_extraction` inflated from
     ~32 s (first chunk) to **~120 s** (last) as ~10 chunks contended for the
     same LiteLLM deployment. Same root cause as the cloud embedding story in
     `cognee_performance_tuning.md` §16 (no per-model TPM/RPM headroom).
   - **Neptune connection pool exhausted** — repeated
     `Connection pool is full, discarding connection: …neptune-graph… pool
     size: 10`. Four concurrent docs × `GRAPH_UPSERT_MAX_CONCURRENCY=8`
     overwhelmed the botocore default pool of 10; `neptune.query` cumulative
     hit **595 s over 165 calls**, individual calls climbing to 8.4 s.
3. **Haiku summary offload is still free** — 38.7 s cumulative, entirely hidden
   under the graph branch, exactly as in Case 1.
4. **Embedding + Milvus writes dominate `add_data_points`** — 3072-dim embedding
   cumulative ~324 s and `Entity_name` writes hitting the 256-row batch cap
   (up to 53 s) confirm Case 1's payload-bound diagnosis, amplified by volume.
5. **Action for multi-doc:** raise the **Neptune boto connection-pool size**
   (>10) so concurrent docs don't thrash it, and give the embedding/extraction
   LiteLLM deployments real TPM/RPM headroom (see performance-tuning §16). The
   3072→1024 embedding change (Case 2) will also shrink the biggest
   `add_data_points` component here.

---

## 6. Case 3 — Titan v2 @ 1024, single doc (embedding-model swap)

**Config:** identical to Case 1 (Haiku summaries · Sonnet 4-6 extraction · same
~20 KB `SAP SI_DPV_Industry_insights` doc · 3 chunks), but the **embedding model
is `openai/bedrock-amazon-titan-embed-text-v2` @ 1024-dim** instead of Azure
`text-embedding-3-large` @ 3072-dim. Fresh dataset (`test8`) so Milvus created
clean 1024-dim collections.
**Pipeline wall:** 17:49:21.2 → 17:54:05.6 = **~284.4 s** (Case 1 was ~131 s).
Graph: **138 entities · 197 relationship edge-types**.

> **The surprise: smaller vectors, *slower* run.** Dropping from 3072→1024 dims
> should shrink `add_data_points`, and it did shrink the *payload* — but the run
> more than **doubled**. The cause is not vector width, it's the **embedding
> API shape**: Amazon Titan Text Embeddings V2 accepts **one `inputText` per
> Bedrock invocation**, so a 197-item batch becomes ~197 sequential proxy→Bedrock
> calls. Azure `3-large` embeds the whole batch in a few HTTP round-trips.

### 6.1 Full stage + substage breakdown (single table)

Same layout as §4.1. Stages are sequential ⇒ **stage rows sum to the total**.

| Level | Stage / sub-step / component | Critical-path wall | Cumulative | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | 0.00 s | — | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.04 s | — | 3 chunks, trivial |
| **Stage** | **`extract_graph_and_summarize`** | **106.99 s** | — | 38 % of total; gather(graph, summary) |
| ├ branch | `graph_branch` (extraction + integrate) | 106.98 s | — | the critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **~104.9 s** | 214.5 s /3 chunks | 3 concurrent: 51.6 / 57.9 / **104.9** s ⇒ wall ≈ slowest. Bump vs Case 1 (60 s) is **proxy latency variance**, not the embedding swap |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 2.00 s | — | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 1.87 s | — | remote graph round-trips |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 0.10 s | — | trivial |
| └ branch | `summary_branch` (Haiku, **parallel**) | 9.99 s | — | hidden under the 107 s graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **177.05 s** | — | 62 % of total; **Titan embedding-dominated** |
| ├ component | Embedding (Titan v2 @ 1024-dim) | — | **151.02 s** | `embed_cumulative` → 151 s; **~85 % of stage** (vs ~51 s for Azure in Case 1) |
| ├ component | Milvus `create_data_points` (all collections) | — | 172.55 s | overlapped; **includes** the per-text Titan embed calls |
| │&nbsp;&nbsp;├ | `EdgeType_relationship_name` (197 pts) | — | **80.38 s** | 197 single-text Titan calls (~0.4 s each) — was 11.8 s on Azure |
| │&nbsp;&nbsp;├ | `Entity_name` (138 pts) | — | **45.88 s** | 138 single-text Titan calls (~0.33 s each) — was 23.8 s on Azure |
| │&nbsp;&nbsp;├ | `EntityType_name` (13 pts) | — | 16.30 s | |
| │&nbsp;&nbsp;├ | `DocumentChunk_text` (3 pts) | — | 13.98 s | |
| │&nbsp;&nbsp;├ | `TextSummary_text` (3 pts) | — | 10.00 s | |
| │&nbsp;&nbsp;└ | `TextDocument_name` (1 pt) | — | 6.00 s | |
| ├ component | Neptune `add_nodes` | 5.78 s | — | 1 batched call |
| ├ component | Neptune `add_edges` | 5.97 s | — | 1 batched call |
| └ component | Milvus `create_collection` (×6) | 0.42 s | — | one-time per collection |
| **TOTAL** | **cognify pipeline** | **~284 s** | — | classify + chunk + extract+summarize + add_data_points |

### 6.2 Case 3 conclusions

1. **Titan v2 is the wrong tool for this workload.** Cognee emits many small
   texts per doc (here 138 entities + 197 edge-types + chunks/summaries).
   Titan's **one-text-per-request** contract turns each batch into hundreds of
   sequential Bedrock calls, so `add_data_points` went **56 s → 177 s** even
   though the vectors are 3× smaller. Net cognify: **131 s → 284 s (~2.2×)**.
2. **Dimension count was never the real `add_data_points` cost here — batchability
   and round-trips are.** Case 2 (§7) confirms this: Azure @1024 (still batching)
   left embedding time flat vs @3072. So **provider batch support + per-call
   round-trip latency ≫ vector width** for this pipeline; Titan loses on the
   first, and shrinking dims doesn't help either way.
3. **Embedding is now 85 % of `add_data_points`** (151 of 177 s) vs ~91 % of a
   much smaller stage in Case 1 — the composition is the same, the magnitude is
   what exploded.
4. **Extraction difference is noise, not signal.** The 74 → 107 s move in
   `extract_graph_and_summarize` is one slow Sonnet chunk (105 s) on the shared
   LiteLLM proxy — unrelated to the embedding model. Keep this in mind before
   attributing it to Titan.
5. **Recommendation:** for an apples-to-apples 1024-dim comparison, run **Case 2
   (Azure `3-large` @ 1024)** — that isolates dimension while keeping batch
   embedding. Only consider Titan if the proxy/Bedrock side can batch inputs
   (or if we pre-batch far fewer, larger texts).

---

## 7. Case 2 — Azure `3-large` @ 1024, single doc (the clean dimension test)

**Config:** identical to Case 1 (Haiku summaries · Sonnet 4-6 extraction · same
~20 KB `SAP SI_DPV_Industry_insights` doc · 3 chunks), but Azure
`text-embedding-3-large` runs at **`EMBEDDING_DIMENSIONS=1024`** with
`COGNEE_EMBED_KEEP_DIMENSIONS=true` (so the dimensions-strip patch forwards
`dimensions=1024` to the proxy instead of forcing 3072). Fresh dataset
(`test11024`) ⇒ Milvus built clean 1024-dim collections. Confirmed in the log:
`aembedding kwargs={… 'dimensions': 1024} has_dimensions=True`.
**Pipeline wall:** 07:13:00.57 → 07:14:59.28 = **~118.7 s** (Case 1 was ~131 s).
Graph: **141 entities · 175 relationship edge-types** (≈ Case 1's 133 / 172).

> **The result that matters: embedding did NOT get faster.** `embed_cumulative`
> ended at **53.67 s** — essentially identical to Case 1's ~53 s at 3072 dims.
> Dropping the vector to a third of the width saved **~0 s** on embedding. The
> ~13 s lower total is `add_data_points` Milvus/proxy jitter, not the dimension
> change. This **refutes** the Case 1 hypothesis that "3072→1024 will cut a big
> slice off add_data_points."

### 7.1 Full stage + substage breakdown (single table)

Same layout as §4.1. Stages are sequential ⇒ **stage rows sum to the total**.

| Level | Stage / sub-step / component | Critical-path wall | Cumulative | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | 0.00 s | — | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.08 s | — | 3 chunks, trivial |
| **Stage** | **`extract_graph_and_summarize`** | **72.72 s** | — | 61 % of total; unchanged vs Case 1 (embedding-independent) |
| ├ branch | `graph_branch` (extraction + integrate) | 72.72 s | — | the critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **70.90 s** | 175.8 s /3 chunks | 3 concurrent: 34.0 / 70.9 / 70.9 s ⇒ wall ≈ slowest. Higher than Case 1 (60 s) = **proxy variance**, not the 1024 swap |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 1.81 s | — | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 1.67 s | — | remote graph round-trips |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 0.11 s | — | trivial |
| └ branch | `summary_branch` (Haiku, **parallel**) | 8.96 s | — | hidden under the 72 s graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **45.42 s** | — | 38 % of total; embedding round-trip-bound |
| ├ component | Embedding (Azure 3-large @ **1024-dim**) | — | **53.67 s** | `embed_cumulative` → 53.7 s (overlapped, concurrency 10) — **same as Case 1 @3072** |
| ├ component | Milvus `create_data_points` (all collections) | — | 75.13 s | overlapped; **includes** the embed call |
| │&nbsp;&nbsp;├ | `Entity_name` (141 pts) | — | 23.33 s | biggest single write — **23.8 s Case 1, unchanged** |
| │&nbsp;&nbsp;├ | `DocumentChunk_text` (3 pts) | — | 17.40 s | up from 8.8 s Case 1 (jitter) |
| │&nbsp;&nbsp;├ | `TextDocument_name` (1 pt) | — | 10.15 s | |
| │&nbsp;&nbsp;├ | `EdgeType_relationship_name` (175 pts) | — | 10.11 s | |
| │&nbsp;&nbsp;├ | `EntityType_name` (13 pts) | — | 8.97 s | |
| │&nbsp;&nbsp;└ | `TextSummary_text` (3 pts) | — | 5.17 s | |
| ├ component | Neptune `add_nodes` | 5.75 s | — | 1 batched call |
| ├ component | Neptune `add_edges` | 4.70 s | — | 1 batched call |
| └ component | Milvus `create_collection` (×6) | 0.37 s | — | one-time per collection |
| **TOTAL** | **cognify pipeline** | **~118.7 s** | — | classify + chunk + extract+summarize + add_data_points |

### 7.2 Case 2 conclusions

1. **Vector width is NOT the `add_data_points` lever.** 3072→1024 left
   `embed_cumulative` flat at ~53 s and `Entity_name` write flat at ~23 s. At this
   volume the cost is **per-call proxy→Azure round-trip latency**, not the bytes of
   the vector. 1024-dim payload savings are lost in HTTP/queueing overhead.
2. **This closes the Case 1/1b hypothesis.** The prediction that dropping to 1024
   "cuts a big slice" was wrong for latency. It still has a real *storage/memory*
   benefit (Milvus holds 3× smaller vectors) and is Matryoshka-safe for quality, so
   it's a fine default — just **don't expect a speed-up** from it.
3. **The two real bottlenecks are unchanged from Case 1:** ① Sonnet
   `relationship_extraction` (70.9 s here; **model/output-bound** → the Case P
   prompt-tuning lever), ② embedding **round-trip** cost (→ batch fewer/larger
   requests + give the LiteLLM embedding deployment TPM/RPM headroom, per
   `cognee_performance_tuning.md` §16). Neither is helped by dimension count.
4. **Extraction bump is proxy noise.** 60 s (Case 1) → 71 s (Case 2) tracks the
   shared LiteLLM proxy, not the embedding config — same caveat as Case 3.

---

## 8. Case P — tuned extraction prompt (the extraction-latency lever)

**Config:** Azure @1024 · Haiku summaries · Sonnet 4-6 extraction, but the graph
system prompt is overridden via **`GRAPH_PROMPT_PATH` →
`Cognee-Service/prompts/generate_graph_prompt_fast.txt`** (adds an "output
economy" block: node `description` ≤ ~12 words, aggressive coreference merge, one
canonical edge per pair, skip trivial edges). Same ~20 KB SAP doc · 3 chunks ·
fresh dataset `test1graphcustom`.
**Pipeline wall:** 07:25:30.7 → 07:27:01.7 = **~91.0 s** (Case 2 @1024 was ~119 s).
Graph: **107 entities · 11 entity-types · 149 relationship edge-types**.

> **This is the first lever that moved the extraction floor.** `relationship_
> extraction` max dropped **70.9 s → 38.6 s** and `extract_graph_and_summarize`
> **72.7 s → 44.0 s (−39 %)** — because the tuned prompt makes Sonnet emit fewer
> output tokens (the big chunk `9f8f08a3` went 65 nodes/212 edges → **53/162**;
> same `datapoint_id`, so directly comparable). Latency really is ∝ output tokens.

### 8.1 Functional check — the graph is NOT broken

The screenshot showing "0 docs · 0 chunks · **15 entities · 1 edges**" is a
**scoped/sampled render artifact**, not the persisted graph. The "0 docs/0 chunks"
in the same panel is the tell — it isn't reading this dataset's partition. The
logs prove a rich, connected graph was persisted:

- big chunks extracted **53 nodes/162 edges** and **68 nodes/170 edges**;
- **`neptune.add_edges call=10.610s calls=1`** (edges written to Neptune);
- **149** rows upserted to `EdgeType_relationship_name`, **107** to `Entity_name`.

The prompt made the graph **leaner** (141→107 entities, −24 %; 175→149 edge-types)
**by design** (coreference merge + no redundant edges) — not empty. Verify quality
with a `GRAPH_COMPLETION` search rather than the viz panel.

### 8.2 Full stage + substage breakdown (single table)

Same layout as §4.1. Stages are sequential ⇒ **stage rows sum to the total**.

| Level | Stage / sub-step / component | Critical-path wall | Cumulative | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | 0.00 s | — | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.09 s | — | 3 chunks |
| **Stage** | **`extract_graph_and_summarize`** | **44.01 s** | — | 48 % of total; **−39 % vs Case 2** |
| ├ branch | `graph_branch` (extraction + integrate) | 44.01 s | — | critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **38.57 s** | 100.4 s /3 chunks | 27.5 / 34.3 / 38.6 s — **down from 70.9 s** (fewer output tokens) |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 5.38 s | — | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 5.28 s | — | remote graph round-trips |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 0.08 s | — | trivial |
| └ branch | `summary_branch` (Haiku, **parallel**) | 9.88 s | — | still hidden under graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **46.28 s** | — | 51 % of total; embedding + edge-phase bound |
| ├ component | Embedding (Azure @1024) | — | 48.91 s | `embed_cumulative` (overlapped) |
| ├ component | Milvus `create_data_points` (node types, **parallel, sem=4**) | — | — | started ~simultaneously |
| │&nbsp;&nbsp;├ | `Entity_name` (107 pts) | — | 24.54 s | dominates the node phase |
| │&nbsp;&nbsp;├ | `EntityType_name` (11 pts) | — | 12.38 s | |
| │&nbsp;&nbsp;├ | `TextDocument_name` (1 pt) | — | 11.55 s | waited for a sem=4 slot |
| │&nbsp;&nbsp;├ | `DocumentChunk_text` (3 pts) | — | 8.17 s | |
| │&nbsp;&nbsp;└ | `TextSummary_text` (3 pts) | — | 4.66 s | |
| ├ component | `EdgeType_relationship_name` (149 pts) | — | 9.39 s | **edge phase — runs AFTER the node phase** (gathered w/ add_edges) |
| ├ component | Neptune `add_edges` | 10.61 s | — | 1 call; edge phase |
| ├ component | Neptune `add_nodes` | 5.54 s | — | 1 call; node phase |
| ├ *(cross-cutting)* | Neptune `query` (edge upsert lookups) | — | ~16 s | ~45 calls in the edge phase — remote tax |
| **TOTAL** | **cognify pipeline** | **~91 s** | — | |

### 8.3 Case P conclusions

1. **Prompt tuning is the real extraction lever.** −39 % on the model-bound stage,
   −23 % on total wall, with a leaner-but-intact graph. Keep it.
2. **Functional integrity confirmed by logs** (149 edge-types, add_edges 10.6 s,
   162–170 edges/chunk). The graph panel undercount is a render-scope artifact —
   always verify graph quality with a `GRAPH_COMPLETION` search, not the viz.
3. **Next latency target is inside `add_data_points`:** the **EdgeType embed runs
   sequentially after the node phase**. Node-type embeds are already parallel
   (sem=4). Overlapping the EdgeType embed with the node phase could shave ~9 s.

---

## 9. Case LS — lean extraction schema (drop `Node.description`)

**Config:** Azure @1024 · Haiku summaries · Sonnet 4-6 extraction, but
`COGNEE_LEAN_GRAPH_SCHEMA=true` swaps the LLM-facing response model for a lean
`KnowledgeGraph` whose `Node` has **no `description` field** (rehydrated to `""`
downstream so all consumer types are unchanged). Same ~20 KB SAP doc · 3 chunks ·
fresh dataset `testleanschema1`.
**Pipeline wall:** 09:53:56.2 → 09:56:12.4 = **~136 s** (Case 2 @1024 was ~119 s;
Case P tuned prompt was ~91 s).
Graph: **~201 entities · ~236 relationship edge-types** (from Milvus upserts).

> **The hypothesis failed.** Removing the per-node `description` was supposed to
> cut output tokens and therefore extraction time. Instead the model **reallocated
> the freed budget into more nodes and edges** — the big chunk `9f8f08a3` went
> **105 nodes / 340 edges** here vs **65/212** stock (Case 2) and **53/162** tuned
> (Case P), same `datapoint_id`. So total output volume didn't fall, extraction
> rose (72.7 → 87.6 s), and the denser graph made embedding + edge-writes heavier.
> Net: **slower, denser, and no descriptions** (a retrieval-quality loss).

The name-fix worked: **no `_LeanKnowledgeGraph`/Bedrock `toolChoice` errors and no
`[lean-schema] fell back to stock` lines** — the lean model registered under the
stock tool name `KnowledgeGraph` and drove every chunk. This session also hit a
**slow Neptune window** (`neptune.query` ~7.8 s each vs ~3.5 s typical), inflating
`add_data_points` and the wall beyond the schema's own effect.

### 9.1 Full stage + substage breakdown (single table)

Same layout as §4.1. Stages are sequential ⇒ **stage rows sum to the total**.

| Level | Stage / sub-step / component | Critical-path wall | Cumulative | Notes |
|---|---|---|---|---|
| **Stage** | `classify_documents` | 0.00 s | — | trivial |
| **Stage** | `extract_chunks_from_documents` (parse + chunk) | 0.09 s | — | 3 chunks |
| **Stage** | **`extract_graph_and_summarize`** | **87.57 s** | — | 64 % of total; **+20 % vs Case 2** despite fewer fields |
| ├ branch | `graph_branch` (extraction + integrate) | 87.55 s | — | critical path |
| │&nbsp;&nbsp;├ substep | `relationship_extraction` (Sonnet, per chunk) | **~81.1 s** | — | derived = graph_branch − graph_integrate; **denser graph, not fewer tokens** |
| │&nbsp;&nbsp;└ substep | `graph_integrate` | 6.44 s | — | wraps the two below |
| │&nbsp;&nbsp;&nbsp;&nbsp;├ | `existing_edge_lookup` (Neptune read) | 5.43 s | — | remote round-trips (slow window) |
| │&nbsp;&nbsp;&nbsp;&nbsp;└ | `graph_expansion` (entity build + ontology) | 0.96 s | — | more entities than Case 2 |
| └ branch | `summary_branch` (Haiku, **parallel**) | 10.35 s | — | still hidden under graph branch ⇒ **free** |
| **Stage** | **`add_data_points`** | **47.66 s** | — | 35 % of total; embedding + edge-write bound |
| ├ component | Embedding (Azure @1024) | — | **86.63 s** | `embed_cumulative` — **up from 53 s** (more items to embed) |
| ├ component | Milvus `create_data_points` | — | 112.05 s | overlapped; includes embed |
| │&nbsp;&nbsp;├ | `Entity_name` (**201** pts) | — | 36.24 s | vs 141 pts / 23 s Case 2 |
| │&nbsp;&nbsp;├ | `EdgeType_relationship_name` (**236** pts) | — | 28.43 s | vs 175 pts / 10 s Case 2 |
| │&nbsp;&nbsp;├ | `EntityType_name` (15 pts) | — | 20.54 s | |
| │&nbsp;&nbsp;├ | `DocumentChunk_text` (3 pts) | — | 16.12 s | |
| │&nbsp;&nbsp;├ | `TextSummary_text` (3 pts) | — | 5.29 s | |
| │&nbsp;&nbsp;└ | `TextDocument_name` (1 pt) | — | 5.44 s | |
| ├ component | Neptune `add_edges` | **18.30 s** | — | 1 call; **up from 4.7 s** — 340-edge chunk + slow window |
| ├ component | Neptune `add_nodes` | 7.75 s | — | 1 call |
| └ component | Milvus `create_collection` (×6) | 0.88 s | — | one-time |
| *(cross-cutting)* | Neptune `query` (whole run) | — | ~294 s | many **7.8 s** calls — slow remote window this session |
| **TOTAL** | **cognify pipeline** | **~136 s** | — | |

### 9.2 Case LS conclusions

1. **Schema-field removal is NOT a latency lever.** Extraction cost scales with the
   **number of structured-output items (nodes + edges)**, not with whether each node
   carries a `description`. Free up the description budget and the model simply emits
   more items (105/340 vs 65/212), so tokens — and time — don't drop.
2. **It actively hurt here:** extraction 72.7 → 87.6 s, graph 141 → 201 entities,
   `embed_cumulative` 53 → 87 s, `add_edges` 4.7 → 18.3 s, wall 119 → 136 s — plus
   empty entity descriptions (worse `Entity_name` embeddings for retrieval).
3. **Contrast with Case P:** the tuned prompt won (−39 % extraction) precisely
   because it instructed **fewer items** (coreference merge, skip trivial edges).
   That — reducing item count — is the true token/latency lever, and it belongs in
   the **prompt**, not the schema.
4. **Patch is sound, result is not.** The Bedrock tool-name fix (reuse stock name
   `KnowledgeGraph`) worked cleanly. **Reverted** `COGNEE_LEAN_GRAPH_SCHEMA=false`;
   keep the finding, drop the lever.

---

## 10. Next cases to run

Run these one at a time and append a row to §3 (and a §4-style breakdown if a
case is surprising):

- **Case 2 — Azure `3-large` @ 1024** — ✅ **done (see §7).** Result: **~119 s**,
  and the key finding is a **null**: `embed_cumulative` stayed ~53 s (same as
  3072), so dimension width is **not** a latency lever here. `add_data_points`
  is round-trip-bound, not payload-bound. 1024 remains a fine storage default,
  just not a speed-up.
- **Case 3 — Titan v2 @ 1024** — ✅ **done (see §6).** Result: **~284 s, ~2.2×
  slower** than Case 1. Titan v2 embeds one text per Bedrock call (no batch), so
  it is *not* a valid 1024-dim latency baseline — use Case 2 for that.
- **Case 4 — summaries on Sonnet** (`COGNEE_SUMMARY_USE_FAST_MODEL=false`).
  Confirms the Haiku offload's effect: expect `extract_graph_and_summarize` to
  stay ~the same *only if* the Sonnet summary still fits under the extraction
  critical path; otherwise it grows.
- **Case P — tuned extraction prompt** — ✅ **done (see §8).** Best result: **~91 s
  (−23 %)**, extraction **−39 %**, graph leaner but intact. **Kept.**
- **Case DP — parallelize `add_data_points` edge phase** (overlap the `EdgeType`
  embed with the node-type embed phase; flag-gated). Node embeds are already
  parallel (sem=4); only the EdgeType write is sequenced after. Potential ~9 s.
- **(Optional) cloud equivalent** of Case 1 for a local-vs-cloud delta.

> **Note:** the EdgeType-embedding skip lever was evaluated and **removed** — it
> only saved ~9 % (the `EdgeType` embed/write) and risked confusing graph-quality
> comparisons, so we keep stock edge behavior. Azure @1024 (Case 2) turned out to
> be a **latency null** (§7). The remaining real levers are **Case P (prompt-tuned
> extraction)** for the Sonnet wall and **proxy TPM/RPM + batching** for embedding.

> When adding a case: keep the doc + chunk count constant so the comparison is
> clean; change exactly one variable per case.
