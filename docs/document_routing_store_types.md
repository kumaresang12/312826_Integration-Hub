# Document Structure-Aware Store Routing

Route each uploaded document to the storage that fits its shape, and keep one
unified query path. Entity-rich prose gets a knowledge graph; tabular / record
data is embedded only. The decision is made **per document** at upload and
applied at cognify time.

- `vector`        — embed chunks only (no entity graph). For CSV / spreadsheets /
  JSON records / forms / specs whose facts decompose poorly into a graph.
- `vector_graph`  — embed chunks **and** build the entity/relationship graph
  (optionally ontology-guided). For narrative / prose / entity-rich documents.

> Cognee **always** embeds chunks; the graph-extraction step is the only optional
> part of the pipeline. So `store_type` really means *"did we build the entity
> graph for this document?"* — it is never graph-only.

---

## Why this design

- **Quality + cost.** Running LLM entity extraction over a price list or a CSV
  wastes tokens and pollutes the graph with low-value nodes. Prose is where the
  graph pays off (multi-hop reasoning, entity linking).
- **No retrieval fragmentation.** Because vectors cover *every* document and the
  graph is an *additive* layer, a single query path works for mixed collections.
  Retrieval defaults to **`AUTO`** (see [AUTO retrieval router](#auto-retrieval-router)),
  a profile-aware router that picks the right cognee built-in search type per
  query, with `FEELING_LUCKY` as the fallback.

---

## Classification (hybrid cascade)

Implemented in `Cognee-Enterprise-Memory/server/ingest/document_classifier.py`.
The cascade asks **two questions in order** — *SHAPE* (tabular vs prose) then,
for prose, *VALUE* (does it have enough entities/relationships to justify a
graph?) — and short-circuits as soon as a stage is confident. All graph-value
stages score on **one axis**: `1.0` = relationship-rich prose (`vector_graph`),
`0.0` = pure table (`vector`).

| Stage | Q | Signal | Result |
|------|---|--------|--------|
| 0. file-type | SHAPE | Extension is unambiguously tabular (`csv,tsv,xlsx,xls,parquet,json,jsonl,ndjson`). | `vector` |
| 1. shape | SHAPE | **Docling** layout analysis (table-vs-narrative element ratio) for PDF/DOCX/PPTX; else a regex **table ratio** (HTML `<table>`, markdown tables, delimiter-consistent rows, JSON arrays). | ratio ≥ `…TABLE_RATIO_HIGH` → `vector`; prose/ambiguous → fall through |
| 2a. ontology | VALUE | If the collection has an ontology, score term coverage **weighting relationship predicates (`owl:ObjectProperty`) far above class nouns** — a table matches the nouns but not the predicates; prose matches both. `score = w·predicate_cov + (1−w)·class_cov`. | score ≥ `…ONTOLOGY_MIN_COVERAGE` → `vector_graph`; else fall through |
| 2b. ner | VALUE | **Entity/relationship density**: spaCy subject-verb-object relations + NER (default), or GLiNER zero-shot NER. `graph_value = w·rel_ratio + (1−w)·entity_ratio`. | gv ≥ `…GRAPH_VALUE_HIGH` → `vector_graph`; gv ≤ `…GRAPH_VALUE_LOW` → `vector`; middle band → stage 3 |
| 3. LLM | VALUE | Zero-shot structured/unstructured label over a text sample (only for the ambiguous band). | `vector` / `vector_graph` |

**Why this order (and not ontology-first):** the SHAPE gate runs before the
value stages so a tabular file (e.g. a salary CSV whose columns happen to match
an HR ontology) is routed to `vector` and never dragged into the graph by a
lexical ontology match. Relationship-density is the real "is a graph worth it?"
signal; ontology predicates and the LLM corroborate it.

If text can't be extracted (e.g. an unparsable PDF) the document takes the prose
mapping (`vector_graph`); when no value stage is confident it leans on the shape
score (clearly-prose → `vector_graph`) then the configured default.

**Dependency-tolerant:** every heavy stage degrades to the next when its library
is absent — Docling → regex shape; spaCy/GLiNER → LLM; rdflib → regex ontology
scrape; LLM skipped when the LiteLLM endpoint is unconfigured. So the service
runs even if the NLP extras are trimmed, just with coarser routing. Heavy NER/
Docling calls run in a worker thread so they never block the event loop.

Recorded per file (in `em.em_files`): `docset_id`, `store_type`,
`classify_source` (`filetype|shape|ontology|ner|llm|default|manual`),
`classify_confidence`, and `classify_detail` (JSONB: `graph_value`,
`predicate_coverage`/`class_coverage`, `table_ratio`/`shape_source`,
`relations`/`entities`, …). The UI surfaces `classify_detail` as a hover tooltip
on the upload summary and the file dashboard's **Store** column, so you can see
*why* each document was routed.

---

## Routing granularity: document vs dataset

`EM_STORE_ROUTING_GRANULARITY` selects how the `store_type` decision is made.
Both modes share the SAME per-document cascade above; they differ only in *how
many* documents are classified and *when*.

### `document` (default)
Every file is classified at upload and routed independently. A dataset can be a
mix of `vector` and `vector_graph` documents; retrieval uses the AUTO probe to
handle the mix. This is the per-document behaviour described elsewhere in this
doc.

### `dataset`
One `store_type` is chosen for the WHOLE dataset, decided at cognify by sampling
(so a 10k-document dataset doesn't pay to classify all 10k):

1. **ADD** — files are recorded WITHOUT classification (`store_type='pending'`,
   `classify_source='deferred'`). No per-file LLM/NER cost at upload.
2. **COGNIFY** — EM:
   - computes a sample size `k = clamp(round(SAMPLE_FRACTION·n), SAMPLE_MIN, SAMPLE_MAX)` capped at `n`;
   - pulls the raw bytes of `k` random documents from upstream
     (`POST /api/v1/datasets/sample_text`, mounted by `run_upstream_cognee.py`);
   - runs each through the **same cascade** (stages 0-3) → a binary `vector` /
     `vector_graph` label per sampled doc;
   - votes: `prose_fraction = #vector_graph / #classified`;
     `decision = vector_graph if prose_fraction >= DATASET_GRAPH_MIN_FRACTION else vector`
     (empty/failed sample → `EM_STORE_ROUTING_DEFAULT`);
   - stamps **every** file with `decision` (`store.set_all_store_types`,
     `classify_source='dataset'`);
   - cognifies the whole dataset via the routed wrapper with a UNIFORM map (so a
     `vector_graph` dataset gets the full ontology-guided pipeline and a `vector`
     dataset gets the strict zero-graph pass for all docs).
3. **SEARCH** — the collection is homogeneous, so AUTO resolves directly via the
   `pure_vector` (→ `RAG_COMPLETION`) / `pure_graph` (→ `FEELING_LUCKY` + fallback)
   branches; the mixed-collection probe is skipped.

```
add     ─▶ record files as pending (no classify)
cognify ─▶ sample k docs ─▶ classify sample ─▶ majority vote ─▶ ONE store_type
        └▶ set_all_store_types(all files) ─▶ cognify_routed (uniform map)
search  ─▶ homogeneous ─▶ RAG_COMPLETION (vector) | FEELING_LUCKY (graph)
```

If the upstream sample endpoint is missing (older build) the dataset decision
falls back to `EM_STORE_ROUTING_DEFAULT`. Tuning `DATASET_GRAPH_MIN_FRACTION`
biases the vote: higher → prefer `vector` (cheaper), lower → prefer
`vector_graph` (safer recall). Manual per-file overrides are effectively
superseded by the dataset vote in this mode.

---

## End-to-end flow (document mode)

```
upload ─▶ classify (per file) ─▶ record store_type in em_files
                                          │
cognify ─▶ EM reads {filename: store_type} + ontology template
        └▶ POST /api/v1/cognify/routed (upstream wrapper)
                 ├─ vector_graph docs ─▶ full pipeline (classify→chunk→graph→add_data_points)
                 └─ vector docs       ─▶ reduced pipeline (classify→chunk→add_data_points_vector_only)
search ─▶ FEELING_LUCKY (auto-picks per query; vectors cover all docs)
```

The routed cognify (`Cognee-Service/upstream_ext/cognify_router.py`) fetches the
dataset's `Data` items, partitions them by store type (matching EM filenames to
cognee `Data.name`/`extension`/`raw_data_location`), and runs cognee's pipeline
**twice** over the two disjoint subsets — the `vector` pass reuses the default
task list minus `extract_graph_and_summarize` (and `extract_dlt_fk_edges`). If the
wrapper is absent on an older upstream, EM transparently falls back to the plain
`/api/v1/cognify`.

### Strict zero-graph for `vector` documents

cognee's stock `add_data_points` task *always* writes a Document/DocumentChunk
node skeleton (+ `contains`/`is_part_of` edges) to the graph store, even when
graph extraction is skipped. So merely dropping `extract_graph_and_summarize` is
**not** enough to keep a `vector` document out of the graph. The vector pass
therefore **replaces** `add_data_points` with
`add_data_points_vector_only` (`Cognee-Service/upstream_ext/vector_only_storage.py`),
which embeds the chunks into the vector store and makes **zero** graph writes
(no `graph_engine.add_nodes/add_edges`, no `upsert_nodes/upsert_edges`). Net
result: a `vector` document contributes nothing to the knowledge graph, yet stays
fully retrievable via vector / RAG / CHUNKS search.

> ⚠️ This requires a strict separation between the vector and graph engines
> (e.g. Milvus + Memgraph). If the active engine reports `HYBRID_WRITE`
> (vectors co-located inside the graph), strict zero-graph cannot be guaranteed
> and the task logs a warning.

> 🔁 **Operational note:** the routed wrapper is mounted at Cognee-Service
> startup. After changing `cognify_router.py` / `vector_only_storage.py` you
> **must restart Cognee-Service** — otherwise `POST /api/v1/cognify/routed`
> returns 404 and EM silently falls back to the plain whole-dataset cognify,
> which builds a full graph for *every* document (including `vector` ones). Look
> for `mounted routed-cognify wrapper` at startup and
> `[COGNIFY-ROUTED] … vector=N vector_graph=M` during cognify to confirm routing
> is active.

---

## AUTO retrieval router

`FEELING_LUCKY` picks a search type from the **query text alone** — it is blind to
what's stored. In a mixed collection that's unsafe: a lookup whose data lives only
in a vector-only doc (e.g. *"What is Raj Patel's salary?"* where salaries are in a
`vector` CSV) can be routed to `GRAPH_COMPLETION`, which finds no matching triplets
and answers from empty context (`graph_completion_retriever.py` returns `[]` — no
fallback to vectors).

**`AUTO`** (`Cognee-Enterprise-Memory/server/retrieval.py`) fixes this with
*classification only* — it never builds a custom retriever or fuses results. It
maps the query to **one cognee built-in search type** using the collection's
store-type composition (from `em_files.store_type`) and, for mixed collections, a
**per-document probe**:

| Collection composition | How AUTO decides | AUTO picks |
|---|---|---|
| homogeneous, only `vector` docs | (no probe — graph is empty) | `RAG_COMPLETION` |
| homogeneous, only `vector_graph` docs | (no probe) | `FEELING_LUCKY` → *(fallback `GRAPH_COMPLETION`)* |
| **mixed** | **probe** finds the target doc is a `vector` doc | `RAG_COMPLETION` |
| **mixed** | **probe** finds the target doc is a `vector_graph` doc | `FEELING_LUCKY` → *(fallback `GRAPH_COMPLETION`)* |
| **mixed** | **probe** spans both store types | `FEELING_LUCKY` → *(fallback `GRAPH_COMPLETION`)* |
| **mixed** | probe can't map chunks → fall back to query classifier | `RAG_COMPLETION` / `FEELING_LUCKY` |

> **Graph queries use `FEELING_LUCKY` with a runtime fallback (not a hard pin).**
> For graph collections AUTO uses `FEELING_LUCKY` so cognee's own router adapts per
> query (it picks `NATURAL_LANGUAGE`, `GRAPH_COMPLETION`, `CHUNKS`, … as it sees
> fit). The risk: its selector can pick `NATURAL_LANGUAGE` (LLM-generated Cypher),
> which is brittle on Memgraph and may return nothing. Rather than ban any type,
> the **search layer retries once with `GRAPH_COMPLETION`** (the robust graph-RAG
> retriever — vector-anchored entity search + graph expansion + LLM, *no generated
> Cypher*) whenever a `FEELING_LUCKY` search **errors or returns empty**
> (`EM_AUTO_SEARCH_LUCKY_FALLBACK_*`). This keeps cognee's adaptivity for the many
> queries it handles while guaranteeing graph collections still answer. The
> response then reports `resolved_query_type=GRAPH_COMPLETION` with
> `routing_reason.lucky_fallback`. As extra defense, the Memgraph adapter also
> **sanitizes** Neo4j-style `(?i)` regex (`memgraph_adapter._memgraphify`) so a
> `NATURAL_LANGUAGE` query no longer hard-fails on Memgraph's regex engine.

### Document-identification probe (mixed collections)

For mixed collections AUTO does what you'd do manually: **find which document the
query is about, then route on *that document's* store type.** It runs a cheap
`CHUNKS` vector search (`EM_AUTO_SEARCH_PROBE_TOP_K`, default 5, **no LLM**), maps
each hit back to its source document (`DocumentChunk.is_part_of` → the parent
`Document`, matched to `em_files` by filename/stem), and reads the store types:

- top hits are **`vector`** docs → `RAG_COMPLETION` (the graph has nothing for them).
- top hits are **`vector_graph`** docs → `FEELING_LUCKY` (cognee picks graph or vectors).
- hits **span both** → `FEELING_LUCKY` (covers everything).

So *"who earns more than employee 1010?"* — whose answer sits in a `vector`-only
salary CSV — is now resolved to `RAG_COMPLETION` because the probe lands on that
CSV's chunks, **not** because of how the question is phrased. This costs one extra
(fast) vector round-trip per query, only for mixed collections.

### Fallback: structured-vs-unstructured query classifier

When the probe can't map chunks to documents (e.g. the build doesn't expose the
parent document in the chunk payload), AUTO falls back to classifying the **query**
with the same structured-vs-unstructured framing as the upload document
classifier: a cheap regex of tabular cues (`how many`, `more than`, `salary`,
`top N`, numeric IDs, …) vs entity-relationship cues (`related to`, `reports to`,
`how is X connected`, …); the ambiguous remainder goes to the LLM (Sonnet via the
shared LiteLLM proxy), which **prefers structured when unsure**. Structured →
`RAG_COMPLETION`; unstructured → `FEELING_LUCKY`.

> **Pure-vector safety exception.** "Homogeneous → `FEELING_LUCKY`" holds for
> pure-**graph** collections, but a pure-**vector** collection deliberately uses
> `RAG_COMPLETION`, not `FEELING_LUCKY` — its graph is empty and `FEELING_LUCKY`
> could pick `GRAPH_COMPLETION` and return nothing. Override via
> `EM_AUTO_SEARCH_VECTOR_TYPE` if desired.

The search response echoes the decision so the UI can show it:
`resolved_query_type` (e.g. `RAG_COMPLETION`) and `routing_reason`
(`{has_graph, has_vector, files, reason, target_store, probe_*, …}`). `reason` is
one of `pure_vector`, `pure_graph`, `mixed_probe`, `mixed_fallback`,
`no_store_metadata`, `composition_error`. In the UI the mode line reads
`AUTO → RAG_COMPLETION` (hover for the full reason).

> **Why not always run both vector + graph and merge?** That would be a custom
> fusion retriever. By design AUTO only *classifies* and delegates to cognee's
> built-in retrievers. The residual risk — a relational query about vector-only
> data being routed to the graph — is minimised by the RAG bias, and any forced
> mode is always available as an override.

Config (all optional; sensible defaults):

| Env | Default | Meaning |
|---|---|---|
| `EM_AUTO_SEARCH_ENABLED` | `true` | Gates AUTO search (also requires `EM_FEATURE_DOC_ROUTING`); off → AUTO uses the fallback type |
| `EM_AUTO_SEARCH_VECTOR_TYPE` | `RAG_COMPLETION` | A `vector` target doc, structured query, or pure-vector collection |
| `EM_AUTO_SEARCH_GRAPH_TYPE` | `FEELING_LUCKY` | Homogeneous **pure-graph** collection (cognee adapts per query; auto-falls back on failure) |
| `EM_AUTO_SEARCH_MIXED_GRAPH_TYPE` | `FEELING_LUCKY` | A `vector_graph` target doc / unstructured query in a **mixed** collection |
| `EM_AUTO_SEARCH_LUCKY_FALLBACK_ENABLED` | `true` | Re-run with a robust type when a FEELING_LUCKY search errors/returns empty |
| `EM_AUTO_SEARCH_LUCKY_FALLBACK_TYPE` | `GRAPH_COMPLETION` | The retriever used for that FEELING_LUCKY fallback |
| `EM_AUTO_SEARCH_PROBE_ENABLED` | `true` | Run the per-document CHUNKS probe for mixed collections (off → classifier only) |
| `EM_AUTO_SEARCH_PROBE_TOP_K` | `5` | How many chunks the probe inspects to identify the target document(s) |
| `EM_AUTO_SEARCH_FALLBACK_TYPE` | `FEELING_LUCKY` | Used on store-lookup error |
| `EM_AUTO_SEARCH_LLM_ENABLED` | `true` | LLM structured/unstructured classify for the ambiguous fallback band (else heuristic only) |

---

## Ontology templates

Attach an RDF/OWL/Turtle/N3 file to a collection. It is used two ways:

1. **Classification (stage 0):** documents whose text covers enough ontology
   terms are routed to `vector_graph`.
2. **Extraction:** the ontology is forwarded to the routed cognify and used as the
   `ontology_resolver` (cognee `RDFLibOntologyResolver`) for `vector_graph`
   documents, guiding entity/relationship extraction.

Stored in `em.em_collection_profiles` (bytes + format) alongside the
`default_store_type` and a free-form `classifier_config`.

---

## API (Enterprise Memory)

| Method & path | Purpose |
|---|---|
| `POST /api/v1/collections/{id}/files` | Upload + classify; response includes `routing: {filename: {store_type, source}}` |
| `GET  /api/v1/collections/{id}/files` | List files incl. `store_type`, `classify_source`, `docset_id` |
| `PATCH /api/v1/collections/{id}/files/store-type` | Manual override `{filename, store_type}` |
| `GET  /api/v1/collections/{id}/profile` | Read default store type + ontology status |
| `PUT  /api/v1/collections/{id}/profile` | Set `default_store_type` / `classifier_config` |
| `POST /api/v1/collections/{id}/ontology` | Attach ontology template (multipart `file`) |
| `DELETE /api/v1/collections/{id}/ontology` | Remove ontology template |
| `POST /api/v1/collections/{id}/cognify` | Build graph; routes per document when enabled |

Overrides and ontology changes take effect on the **next cognify** run.

### Upstream wrapper

`POST /api/v1/cognify/routed`

```json
{
  "dataset_name": "EM-DS-230301",
  "store_types": {"prices.csv": "vector", "charter.pdf": "vector_graph"},
  "default_store_type": "vector_graph",
  "ontology_b64": "<base64 RDF/OWL/TTL>",
  "ontology_format": "xml",
  "custom_prompt": null,
  "incremental_loading": true
}
```

---

## UI

Collection detail → **Document store routing**: set the default store type and
attach/clear an ontology template. The **Uploaded files** table shows a **Store**
column with each document's decision (hover for the classification source) and an
inline dropdown to override it.

Search → **Query type** defaults to **AUTO** (profile-aware; `FEELING_LUCKY`
remains selectable). The result header shows `AUTO → <resolved type>`.

---

## Configuration

All `EM_*` knobs (see `Cognee-Enterprise-Memory/server/config.py`):

| Env var | Default | Meaning |
|---|---|---|
| `EM_FEATURE_DOC_ROUTING` | `true` | **Master feature flag** for the whole feature: classify on ADD + routed/custom cognify + AUTO search. Off → legacy end-to-end (no classify, plain cognify, no AUTO) regardless of the granular flags below; on → granular flags apply |
| `EM_STORE_ROUTING_ENABLED` | `true` | Gates classify + routed cognify; off → everything `vector_graph` via plain cognify |
| `EM_STORE_ROUTING_DEFAULT` | `vector_graph` | Fallback when inconclusive |
| `EM_STORE_ROUTING_GRANULARITY` | `document` | `document` = classify every file at upload, route per doc · `dataset` = sample + majority-vote ONE store type for the whole dataset at cognify (see below) |
| `EM_STORE_ROUTING_SAMPLE_FRACTION` | `0.3` | Dataset mode: fraction of docs to sample (`k = clamp(round(frac·n), min, max)`) |
| `EM_STORE_ROUTING_SAMPLE_MIN` | `3` | Dataset mode: minimum sample size |
| `EM_STORE_ROUTING_SAMPLE_MAX` | `25` | Dataset mode: maximum sample size |
| `EM_STORE_ROUTING_DATASET_GRAPH_MIN_FRACTION` | `0.5` | Dataset mode: fraction of the sample that must be `vector_graph` (prose) for the whole dataset to be `vector_graph`; else `vector`. `0.5` = simple majority |
| `EM_STORE_ROUTING_TABULAR_EXTENSIONS` | `csv,tsv,xlsx,xls,parquet,json,jsonl,ndjson` | Stage-1 tabular extensions |
| `EM_STORE_ROUTING_PROSE_EXTENSIONS` | `pdf,docx,doc,txt,md,markdown,html,htm,rtf,rst` | Prose candidates |
| `EM_STORE_ROUTING_TABLE_RATIO_HIGH` | `0.6` | Shape ratio ≥ → `vector` |
| `EM_STORE_ROUTING_TABLE_RATIO_LOW` | `0.2` | Shape ratio ≤ → prose default `vector_graph` (when no value signal) |
| `EM_STORE_ROUTING_DOCLING_ENABLED` | `true` | Use Docling layout analysis for the shape stage (PDF/DOCX/PPTX) |
| `EM_STORE_ROUTING_DOCLING_EXTENSIONS` | `pdf,docx,doc,pptx,ppt` | Extensions routed through Docling for the shape ratio |
| `EM_STORE_ROUTING_NER_ENABLED` | `true` | Use entity/relationship density (stage 2b) |
| `EM_STORE_ROUTING_NER_PROVIDER` | `spacy` | `spacy` (SVO relations + NER) · `gliner` (zero-shot NER) · `auto` |
| `EM_STORE_ROUTING_SPACY_MODEL` | `en_core_web_sm` | spaCy model for the density stage |
| `EM_STORE_ROUTING_GLINER_MODEL` | `urchade/gliner_mediumv2.1` | GLiNER model (when provider is gliner/auto) |
| `EM_STORE_ROUTING_GRAPH_VALUE_HIGH` | `0.5` | Density ≥ → `vector_graph` |
| `EM_STORE_ROUTING_GRAPH_VALUE_LOW` | `0.2` | Density ≤ → `vector` |
| `EM_STORE_ROUTING_RELATION_WEIGHT` | `0.7` | Weight of relations vs entities in the density score |
| `EM_STORE_ROUTING_ONTOLOGY_PREDICATE_WEIGHT` | `0.7` | Weight of predicate vs class coverage in ontology scoring |
| `EM_STORE_ROUTING_LLM_ENABLED` | `true` | Use LLM for the ambiguous band |
| `EM_STORE_ROUTING_LLM_URL` | `LITELLM_URL` | OpenAI-compatible base URL; falls back to the shared `LITELLM_URL`; empty disables the LLM stage |
| `EM_STORE_ROUTING_LLM_MODEL` | `bedrock-claude-sonnet-4-5` | Model alias for the LLM stage (bare alias, no `openai/` prefix) |
| `EM_STORE_ROUTING_LLM_KEY` | `LITELLM_API_KEY` | Bearer key; falls back to the shared `LITELLM_API_KEY` |
| `EM_STORE_ROUTING_SAMPLE_CHARS` | `8000` | Chars sampled for heuristic/LLM |
| `EM_STORE_ROUTING_ONTOLOGY_MIN_COVERAGE` | `0.15` | Term coverage to "conform" |
| `COGNEE_UPSTREAM_COGNIFY_ROUTED_PATH` | `/api/v1/cognify/routed` | Routed cognify path |
| `COGNEE_UPSTREAM_DATASET_SAMPLE_PATH` | `/api/v1/datasets/sample_text` | Dataset-mode sampling path (upstream wrapper) |

---

## Data model

- `em.em_files` (extended): `docset_id`, `store_type` (`vector|vector_graph`,
  default `vector_graph`), `classify_source`, `classify_confidence`.
- `em.em_collection_profiles` (new): `collection_name` PK, `ontology_template`
  (bytea), `ontology_filename`, `ontology_format`, `default_store_type`,
  `classifier_config` (jsonb). Columns are added via online `ALTER … IF NOT
  EXISTS` migrations on startup, so existing deployments upgrade in place.

---

## Operational notes / limits

- Re-running cognify is idempotent (`incremental_loading=true` skips already-
  processed data items by content hash); manual overrides re-apply the correct
  pipeline on the next run.
- Filename matching between EM and cognee is by `name`/`extension`/basename
  (case-insensitive). Unmatched documents take the collection/global default.
- `unstructured`/`docling` are optional in EM; without them, scanned-PDF table
  detection is weaker and such docs default to the prose mapping.
