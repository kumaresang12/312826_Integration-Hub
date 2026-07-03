# Collection & dataset partitioning for finance banking (HDFC / AIG)

> How to map **Domain → Sub-domain → App** to EM collections and Cognee datasets
> when you need ticket↔SOP graph linkage within an app and **hard isolation**
> between apps (HDFC vs AIG).

Related docs: [app scoping / multi-tenancy](app_scoping_multi_tenancy.md),
[document store routing](document_routing_store_types.md).

---

## Your question, answered directly

| Question | Answer |
|---|---|
| Can tickets and SOP interlink in one dataset? | **Yes** — put both in the **same EM collection** (same Cognee dataset), cognify as `vector_graph`. Entity extraction can link ticket entities to SOP procedures in one graph. |
| If split into multiple datasets, does linkage work? | **No for graph reasoning.** With `GRAPH_DATASET_PARTITION=true` (Memgraph setup), edges **cannot cross** `__partition__` boundaries ([app_scoping_multi_tenancy.md](app_scoping_multi_tenancy.md) §11). IH `search_many` only **merges vector chunks** per dataset — no unified multi-hop graph (`src/reinvention_ai_integration_hub/services/cognee_service.py`). |
| Does Cognee combine multiple dataset graphs for answers? | **Not natively.** One search call = one dataset. Multi-dataset = parallel searches + merge at application layer (weaker than single-graph traversal). |

**Conclusion (hard HDFC / AIG isolation):** use **one collection per app**, and put
**tickets + SOP + knowledge articles together inside that app's collection**.

---

## Recommended layout

```mermaid
flowchart TB
  subgraph domain [Domain: Finance_Banking]
    subgraph hdfc [App: HDFC — Collection hdfc_ops]
      t1[Tickets]
      s1[SOPs]
      k1[Knowledge articles]
      g1[Single vector_graph dataset]
      t1 --> g1
      s1 --> g1
      k1 --> g1
    end
    subgraph aig [App: AIG — Collection aig_ops]
      t2[Tickets]
      s2[SOPs]
      k2[Knowledge articles]
      g2[Single vector_graph dataset]
      t2 --> g2
      s2 --> g2
      k2 --> g2
    end
  end
  hdfc -.->|no graph edges| aig
```

| Layer | Where it lives | Example |
|---|---|---|
| **Domain** | EM collection metadata (`description`, `document_types`, optional profile) — not a storage partition | `finance_banking` in description |
| **App (hard boundary)** | **Separate EM collection** = separate Cognee dataset | `hdfc_ops`, `aig_ops` |
| **Sub-domain** (tickets / SOP / KA) | **Same collection**; tag at upload (see below) | `subdomain=tickets` |
| **Interlink tickets ↔ SOP** | Same collection + `vector_graph` cognify | One graph per app |

### Per-app upload pattern

```http
POST /api/v1/collections/{hdfc_id}/files?app_id=HDFC
  - incident_12345.json      (ticket)
  - sop_card_dispute.pdf     (SOP)
  - ka_password_reset.md     (knowledge article)

POST /collections/{hdfc_id}/cognify   → builds one graph + vectors
POST /collections/{hdfc_id}/search    → ticket↔SOP multi-hop works within HDFC
```

Repeat for AIG in `aig_ops`. **No cross-search** between collections when hard
isolation is required.

---

## Physical vs logical partitioning (what exists today)

```mermaid
flowchart LR
  subgraph physical [Physical isolation]
    milvus[Milvus: per-dataset collections]
    memgraph[Memgraph CE: one DB]
    part["__partition__ = ds_uuid per dataset"]
    memgraph --> part
  end
  subgraph logical [Logical isolation within one dataset]
    nodeset["belongs_to_set / app_id NodeSet tags"]
    emmeta[em_files + em_collections metadata]
  end
```

| Mechanism | Granularity | Cross-link tickets↔SOP? | Your use |
|---|---|---|---|
| **EM collection = Cognee dataset** | App (HDFC vs AIG) | Only **within** same collection | **Primary partition** — separate collections |
| **Memgraph `__partition__`** | Per dataset (`ds_<id>`) | **No** across partitions | Automatic when `GRAPH_DATASET_PARTITION=true` |
| **Milvus collections** | Per dataset | N/A (vectors scoped per dataset) | Automatic with ACL |
| **`app_id` / `node_set`** | Within one dataset | **Yes** — same graph, filter at query | Optional inside HDFC if you later split teams; **not** for HDFC vs AIG if hard isolated |
| **`em_files` metadata** | Per file (`store_type`, `docset_id`) | Routing/alerts only | Record subdomain in metadata |

---

## Sub-domain tagging (tickets / SOP / KA) without splitting datasets

**Do not** create separate collections per sub-domain if you need ticket↔SOP graph links.

**Today:** EM upload exposes a single `app_id` → one `node_set` tag
(`Cognee-Enterprise-Memory/server/routers/collections.py`). Cognee supports
**multiple** tags per node (`belongs_to_set` is `ARRAY<VARCHAR>`), but EM does not
yet expose `subdomain` on upload.

**Practical options now (no code change):**

1. **Metadata only** — store `document_types` / custom metadata on `em_files` for UI and alerts; search whole HDFC collection for interlink queries.
2. **Composite tag** — use `app_id=HDFC-tickets`, `HDFC-sop`, `HDFC-ka` if you need filtered search per sub-domain (cross-tag graph traversal still works when search omits `app_id` filter).

**Optional future enhancement:**

- Extend `POST /collections/{id}/files` with `subdomain` (or `tags[]`) → upstream `node_set=["HDFC", "tickets"]`
- Extend search with `node_name=["HDFC","tickets"]` + `AND` operator (Milvus filter builder: `Cognee-Service/upstream_ext/_milvus_nodeset.py`)

---

## Search mode for ticket ↔ SOP questions

Within one HDFC collection:

| Question type | Retriever | Why |
|---|---|---|
| "What is the SOP step for card dispute?" | `RAG_COMPLETION` or `AUTO` | Fact/procedure text in chunks |
| "Which SOP applies to ticket INC-12345?" | `GRAPH_COMPLETION` or `AUTO` | Multi-hop: ticket entity → related SOP entity |
| Tabular ticket fields | `RAG_COMPLETION` | Graph weak on tables ([app_scoping_multi_tenancy.md](app_scoping_multi_tenancy.md) §7) |

Ensure tickets and SOPs route to **`vector_graph`** (narrative / entity-rich). Pure
tabular ticket exports may route to `vector` — use `EM_STORE_ROUTING` overrides if
relational linking matters ([document_routing_store_types.md](document_routing_store_types.md)).

---

## What NOT to do

| Anti-pattern | Why |
|---|---|
| `hdfc_tickets` + `hdfc_sop` as **two collections** | Graph edges stop at dataset boundary; ticket↔SOP answers degrade to merged chunks only |
| One mega-collection for HDFC + AIG with only `app_id` | Violates **hard isolation**; data shares one partition unless carefully filtered |
| Expect `search_many` across datasets to replace graph | Merges top-k chunks; no cross-dataset entity traversal |

---

## Suggested collection catalog

| EM collection name | App | Contents | Cognify mode |
|---|---|---|---|
| `hdfc_ops` | HDFC | tickets + SOP + KA | `vector_graph` (document or dataset granularity) |
| `aig_ops` | AIG | tickets + SOP + KA | `vector_graph` |

Domain `finance_banking` is documentation/metadata on both collections, not a third dataset.

---

## Future work (not in scope of this doc)

1. EM API: `subdomain` query param + multi-tag `node_set` for tickets/SOP/KA filtering without separate collections.
2. IH/EM federated search endpoint — only if you later need **read-only** cross-app answers without graph links (explicitly weaker).

No infra changes are required for the recommended model; the current Postgres + Milvus + Memgraph partition stack already supports it.
