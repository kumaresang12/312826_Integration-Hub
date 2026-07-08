# dlt Multi-Source Connector into Cognee (via EM) — Assessment

Integration Hub - Cognee Enterprise Memory (EM) + Common Policy Engine (CPE)

- Prepared for: Integration Hub
- Scope: Assessment / design only - no service built this round
- Question answered: Can [dltHub's dlt](https://dlthub.com/product/dlt) ([pypi](https://pypi.org/project/dlt/)) be used to build connectors from many sources (Confluence, SharePoint, generic APIs, etc.) that feed cognee's knowledge graph through EM's governed draft to policy-scan pipeline? Which connectors does it support?

---

## 1. Executive verdict

dlt is a strong fit for the "pull from many enterprise sources into cognee" problem, provided we treat it as an extraction layer and add a thin record/file to document bridge in front of EM.

- Yes, it covers Confluence, SharePoint, and arbitrary APIs. Confluence and SharePoint are not turnkey "verified" connectors, but both are officially supported through dlt's core REST API source using published recipes. Any REST/SQL/filesystem source is in scope.
- The one real design constraint: dlt is record/table to destination oriented, while cognee ingests documents to a knowledge graph. A small transform (record/file to a document) is required. This is straightforward.
- It should run as its own Python 3.12 service (mirroring Policy-Service). dlt does support Python 3.14 (experimental as of dlt 1.28, June 2026; `requires-python = >=3.10,<3.15`), so it can be pip-installed into the cognee 3.14 venv - but it should not be, for dependency-isolation, stability, and lifecycle reasons (see Section 5). This also keeps governance clean: the connector talks to EM over HTTP exactly like the UI does.
- Routing (confirmed): connector uploads land in EM's MinIO draft bucket, pass the Common Policy Engine scan, and only then promote to upstream cognee `/add` + `/cognify`. No new bypass path.

Bottom line: recommended. Build a config-driven Connector-Service around dlt, keep cognee and EM untouched (the same add-on pattern already used for EM/CPE), and stage all connector ingestion through the existing draft to policy-scan gate.

---

## 2. What dlt is

dlt (`pip install dlt`) is an open-source Python EL (extract-load) library. Relevant properties:

- Declarative sources with automatic authentication, pagination, retries, and schema evolution.
- Incremental loading via cursor fields (for example `updated-at` or `version`) with persisted state, so re-runs only pull changed items.
- Pluggable destinations, plus a custom-destination (sink) decorator for reverse-ETL style targets.
- Pure Python, no external orchestration infra required (pair with cron / Temporal for scheduling).

---

## 3. Connector catalog - what dlt supports

### 3.1 Core sources (built into the library; most robust)

| Core source | Covers | Auth |
|---|---|---|
| REST API | Any HTTP/REST API - including Confluence, SharePoint, ServiceNow, Jira, custom internal APIs | Bearer, API-Key, OAuth2, HTTP Basic |
| SQL Database | 30+ engines via SQLAlchemy (Postgres, MySQL, SQL Server, Oracle, Snowflake, etc.) | DB credentials |
| Filesystem / object store | S3, GCS, Azure Blob, local - reads CSV, Parquet, JSONL, and arbitrary files | Cloud credentials |

### 3.2 Verified sources (installed via `dlt init <source> <destination>`)

Community/team-maintained, tested against real APIs: Airtable, Amazon Kinesis, Asana, Chess, Facebook Ads, Freshdesk, GitHub, Google Ads, Google Analytics, Google Sheets, HubSpot, Inbox (IMAP email), Jira, Kafka, Matomo, MongoDB, Mux, Notion, Personio, Pipedrive, Postgres Replication, Salesforce, Scrapy (web scraping), Shopify, Slack, Strapi, Stripe, Workable, Zendesk.

### 3.3 Confluence and SharePoint specifically

Neither is a prebuilt verified source, but both have official dlt REST-API recipes.

Confluence Cloud (HTTP Basic: email + API token):

```python
import dlt
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources

@dlt.source
def atlassian_confluence_source(api_token=dlt.secrets.value):
    config: RESTAPIConfig = {
        "client": {
            "base_url": "https://your-domain.atlassian.net/wiki/rest/api",
            "auth": {"type": "http_basic", "api_token": api_token},
        },
        "resources": [
            {"name": "content", "endpoint": {"path": "content", "data_selector": "results"}},
            {"name": "content_body", "endpoint": {"path": "content/{id}/body"}},
        ],
    }
    yield from rest_api_resources(config)
```

SharePoint - two variants:

- SharePoint Online (recommended): Microsoft Graph, `base_url=https://graph.microsoft.com/v1.0/sites/{site-id}`, OAuth2 client-credentials (Entra app registration). Enumerate `drives`, `drive/items`, and download file content.
- SharePoint on-prem (2013/2016/2019): REST `base_url=https://{site}/_api`, bearer token, resources such as `web/lists` and list items.

### 3.4 Product-management requirement mapping - can everything go through dlt?

The product-management ask lists three connector types (API, Document, Event Stream) across eight source categories. Mapping each to dlt:

| PM requirement | PM connector type | Priority | Through dlt? | dlt mechanism |
|---|---|---|---|---|
| ITSM (ServiceNow, Jira, Remedy) | API (or MCP) | P1 | Yes | REST API source (Jira verified source; ServiceNow / Remedy via REST/Table API) |
| CMDB | API | P1 | Yes | REST API source (for example ServiceNow CMDB tables) |
| Document repositories (SharePoint, Confluence, Google Drive, OneDrive, Box) | Document | P1 | Yes | REST API (MS Graph for SharePoint/OneDrive; Confluence recipe) + filesystem source (Google Drive / Box / S3) + document bridge |
| Monitoring tools (Splunk, Datadog, Dynatrace, AppDynamics, Prometheus) | API then Event Stream | P1 to P2 | Partial | REST API source for historical/alerts/metrics; true live streaming is not dlt (see caveat) |
| Ticket history | API | P1 | Yes | REST API source (ITSM) |
| PDFs, spreadsheets, diagrams | Document | P1 | Yes | filesystem source + document bridge; cognee Docling handles OCR/parsing |
| Structured data | API (DB via API/SQL) | P1 | Yes | SQL Database source (30+ engines via SQLAlchemy) |
| SME interview transcripts | Document | P1 | Yes | filesystem/text + document bridge |

Verdict: 7 of the 8 categories map cleanly to a single dlt-based framework (REST API + SQL + filesystem sources, plus the document bridge). The only partial fit is the monitoring tools' Event Stream mode.

The Event Stream caveat: dlt is a batch / micro-batch EL library, not a real-time streaming bus. It can (a) poll monitoring REST APIs on a schedule - fine for historical alerts and metrics, and near-real-time if polled frequently - and (b) consume Kafka / Amazon Kinesis via verified sources in batches. For genuine sub-second live monitoring, pair dlt with a dedicated streaming consumer (Kafka / Kinesis / webhooks) rather than expecting dlt to be the stream.

Value note (independent of dlt): alerts, incidents, changes, and problems are good knowledge-graph content; raw high-volume metric time-series are a poor fit for a graph regardless of connector. Recommend graphing textual/operational records and leaving metric time-series in their native stores.

### 3.5 Deeper scope point - ingestion into the graph vs live query (do not force everything through dlt)

The requirement table's own reasoning ("CMDB: real-time API access preferable over document ingestion"; "structured data: better ingested directly") points to a distinction dlt alone does not resolve. There are two integration patterns, and the right answer per source is to pick one, not to route everything through dlt:

| Pattern | What it is | Best for | Tooling |
|---|---|---|---|
| Batch ingestion into the graph | Periodically pull, transform to documents, and cognify so content becomes durable graph memory | Slow-changing knowledge: documents, SME transcripts, ticket history for RAG, policies | dlt (this assessment) |
| Live query at agent time | Query the source on demand; no persisted copy in the graph | Fast-changing, highly-structured operational data: CMDB, live metrics, current incident state | Direct API call or an MCP server tool |

Implications for the PM table:

- ITSM "API Connector (or MCP)": if the platform exposes an MCP server, that is a first-class alternative to a dlt API connector. The Integration Hub already has an MCP client path (`src/reinvention_ai_integration_hub/core/mcp_connector.py`). Use MCP/API for real-time queries and actions; use dlt to ingest the historical corpus (closed tickets, runbooks) for retrieval.
- CMDB and "structured data": dlt can ingest them, but a periodic snapshot into the graph goes stale and inflates it. Prefer live API/MCP lookups for current state; optionally ingest slow-changing reference structure only.
- Documents, transcripts, ticket history, PDFs: clean fit for dlt batch ingestion (this is the durable knowledge cognee is built to graph).

Recommendation: adopt a two-pattern strategy - dlt for slow-changing knowledge ingestion, live API/MCP for fast-changing structured/real-time data, and a streaming consumer (not dlt) if true live monitoring is mandated. This directly honors the table's "real-time API preferable" notes instead of overusing dlt.

---

## 4. Core architectural finding - the impedance mismatch

dlt produces records/tables destined for a destination; cognee ingests documents to build a knowledge graph. Bridging is required.

Cognee ingestion contract (verified against the installed package):

- `POST /api/v1/add` is multipart-only. File field name is `data` (repeatable). Raw text must be uploaded as a `.txt` file part (`("data", ("name.txt", bytes, "text/plain"))`) - there is no JSON body or `text` form field. Requires `datasetName` or `datasetId`; optional `node_set`, `run_in_background`. See `cognee/api/v1/add/routers/get_add_router.py`.
- Graph build is a separate `POST /api/v1/cognify` (JSON: `datasets` or `dataset_ids`).
- Auth is flexible (`X-Api-Key`, Bearer JWT, or cookie) and required by default.

Note: cognee's Python SDK `add()` natively accepts dlt resources (`Any  # DltResource, SourceFactory` in `cognee/api/v1/add/add.py`). That is the in-process SDK path (used by the Cognee-Migration / Cognee-CodeGraph sidecars). It is not used here because it bypasses EM governance.

---

## 5. Recommended target architecture

A standalone Connector-Service (Python 3.12, mirroring [Policy-Service](../Policy-Service)) runs dlt, transforms each record/file into a document, and pushes to EM's governed upload API so content lands in the draft bucket and passes policy scan before cognify.

```mermaid
flowchart LR
  subgraph src [External Sources]
    conf[Confluence REST]
    sp[SharePoint Graph]
    api[Any REST API / SQL / Filesystem]
  end
  subgraph conn [Connector-Service Py3.12]
    dltpipe[dlt source extract + incremental]
    xform[record/file -> document render]
  end
  conf --> dltpipe
  sp --> dltpipe
  api --> dltpipe
  dltpipe --> xform
  xform -->|"multipart POST /collections/{id}/files"| em[EM :8095]
  em -->|draft| minio[(MinIO em-drafts)]
  minio --> scan[Policy scan]
  scan -->|gate pass| addapi[cognee /api/v1/add :8091]
  addapi --> cognify[/api/v1/cognify -> knowledge graph/]
```

Ingress endpoint: `POST /api/v1/collections/{collection_id}/files` (multipart field `files`) in [Cognee-Enterprise-Memory/server/routers/collections.py](../Cognee-Enterprise-Memory/server/routers/collections.py). With `EM_POLICY_ENGINE_ENABLED=true`, EM stores the upload to the MinIO draft bucket and defers upstream `/add` to the policy-scan / cognify gate - exactly the requested draft-stage flow. The connector does not touch buckets directly; EM owns draft to scan to gate.

Why a separate service (not the cognee venv):

- Not a hard version block: dlt supports Python 3.14 (experimental as of dlt 1.28; `requires-python = >=3.10,<3.15`), so `pip install dlt` in the cognee 3.14 venv would work. But dltHub recommends 3.11/3.12 for production and flags that some optional extras lack 3.14 wheels - the same class of failure already seen on this 3.14 venv (docling Whisper uninstallable). Source-specific deps (DB drivers, pyarrow, dbt) may not have 3.14 wheels.
- Dependency isolation: dlt pulls a large dependency tree (pendulum, sqlglot, fsspec, orjson, pyarrow, requests, ...) that can clash with cognee's pinned versions if co-located in one venv.
- Lifecycle separation: connectors run on their own schedule/scaling and restart independently; in-process coupling means a connector dependency bump or crash can take the cognee memory server down.
- No in-process benefit: the connector talks to EM over HTTP anyway, so it does not need to share the cognee venv. The repo already standardizes support services on `python:3.12-slim` (Policy-Service).
- Net: run a separate Python 3.12 service for stability and clean decoupling - not because dlt cannot run on 3.14.

---

## 6. Design decision - how dlt feeds the bridge

| Option | How | Verdict |
|---|---|---|
| Extract-only (recommended) | Use dlt sources (`rest_api_source`, `sql_database`, `filesystem`) with incremental cursors; iterate resources in Python; render each item to Markdown/text or fetch the binary for file/attachment resources; POST to EM. | Simplest fit for document ingestion; still gets dlt auth/pagination/incremental state. |
| Custom dlt destination (`@dlt.destination` sink) | Register a sink that POSTs normalized batches to EM. | Keeps dlt load-package/state semantics but is table-batch oriented and awkward per-document. Fallback, not default. |

---

## 7. Record to document mapping (per source)

- Confluence: one document per page; render `body.storage` (HTML) to text/Markdown; carry `space`, `title`, `version`, and URL as metadata; set `node_set` to the space key. Fetch attachments as binaries and send as their own file parts (Docling / the video loader handle them downstream).
- SharePoint (Graph): enumerate drives/items; send native files (docx / pdf / pptx / video) directly as file parts; render list items to text.
- Generic REST / SQL: render each record to a titled Markdown block (stable key to filename), or group N records per document to control graph granularity.

---

## 8. Incremental loading and dedup

- dlt incremental cursors (updated-at / version) persist connector state so only changed items re-extract.
- Cognee dedups by `content_hash`, so re-sending identical documents is safe (unchanged content is skipped).
- Map source identity to a stable filename + `node_set`/dataset so updates replace prior versions. EM `PATCH /update` (by `data_id` + `dataset_id`) is available if a hard replace is required.

---

## 9. Config / secrets pattern

Mirror [Policy-Service/server/config.py](../Policy-Service/server/config.py): a frozen `Settings` dataclass, `load_dotenv()`, `CONNECTOR_*` env vars, and a `.env.example`. Source secrets (Confluence token; SharePoint Graph tenant/client id/secret) come from env or dlt `secrets.toml`; the EM target (`CONNECTOR_EM_URL`, collection id, `CONNECTOR_EM_TOKEN`) is configured the same way. Never commit real secrets.

---

## 10. PROS / CONS vs alternatives

dlt - PROS:

- Broad source coverage; the generic REST source covers Confluence / SharePoint / any API by configuration, not bespoke code.
- Built-in auth, pagination, incremental cursors, retries, schema evolution.
- Python-native, no extra infrastructure; permissive open-source license.

dlt - CONS:

- Record/table oriented - needs the document bridge (Section 6-7).
- Confluence / SharePoint are recipes, not turnkey verified connectors.
- No built-in scheduler - pair with cron or the existing Temporal spike.
- Python 3.14 support is experimental (some extras lack 3.14 wheels); dltHub recommends 3.11/3.12 - run a separate 3.12 service rather than sharing the cognee 3.14 venv.

Alternatives considered:

- Hand-rolled httpx scripts: more code, no state/incremental/schema handling.
- Airbyte / Fivetran: heavier infra, warehouse-centric, overkill for document-to-graph ingestion.
- Cognee SDK-native dlt (`add(dlt_resource)`): elegant but bypasses EM governance - only appropriate for an in-process sidecar, not the governed path.

---

## 11. Key risks / prerequisites

- SharePoint Online requires an Entra (Azure AD) app registration with Microsoft Graph permissions and admin consent - an organizational dependency, not a code task.
- Large binaries / videos: rely on the EM draft bucket + streaming; set explicit size limits.
- Rate limits on Confluence / SharePoint: use dlt pagination + backoff.
- Governance confirmation: connector uploads pass the same Common Policy Engine scan as UI uploads (this is the chosen routing).

---

## 12. Recommended phased roadmap (for when build is greenlit)

1. Phase 1 - Connector-Service skeleton (Py3.12, mirror Policy-Service) + generic `rest_api_source` connector + EM bridge to `/collections/{id}/files`; prove end-to-end with a simple API into a test collection through draft + scan + cognify.
2. Phase 2 - Confluence connector (REST recipe) + page-to-Markdown render + attachments.
3. Phase 3 - SharePoint (Microsoft Graph) connector + native file passthrough.
4. Phase 4 - incremental state, scheduling (cron / Temporal), retries, and an ingestion dashboard.

---

## Appendix A - cognee ingestion endpoints (verified)

| Endpoint | Method | Body | Purpose |
|---|---|---|---|
| `/api/v1/add` | POST | multipart (`data` file parts, `datasetName`/`datasetId`, `node_set`) | Ingest files/text |
| `/api/v1/cognify` | POST | JSON (`datasets` or `dataset_ids`) | Build the knowledge graph |
| `/api/v1/remember` | POST | multipart (same as add) | Add + cognify in one call |
| `/api/v1/update` | PATCH | multipart (`data_id` + `dataset_id`) | Replace an existing document |

EM ingress: `POST /api/v1/collections/{collection_id}/files` (:8095) forwards to cognee `/api/v1/add` (:8091) over httpx, storing to the MinIO draft bucket and gating on policy scan when `EM_POLICY_ENGINE_ENABLED=true`.
