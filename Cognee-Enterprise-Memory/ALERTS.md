# Alerts module — coverage & API contract

A separate alerts plane layered on top of Cognee Enterprise Memory. It is
**API-driven** (the production UI is built by another team; our `ui/index.html`
ships a reference Alerts tab that consumes the exact same endpoints).

- Code: `server/alerts/` (`models`, `store`, `detectors`, `service`, `seed`, `router`)
- Storage: Postgres, **`em` schema** (same DB as upstream Cognee), tables
  `em_alerts` + `em_alert_events`, reusing the shared asyncpg pool.
- Mounted at: `/api/v1/alerts/*` (only when `EM_ALERTS_ENABLED=true`, the default).

**Contents:** §1 Architecture · §2 Detector coverage · §3 Detection flow ·
§4 Lifecycle · §5 API · §6 Config · §7 Figma mapping · §8 **Spec gap assessment**
· §9 Target architecture · §10 Backlog · §11 Quick start

---

## 1. Architecture

```
detectors (ingestion / scheduled)  ─┐
external systems (Presidio, eval,   ├─►  POST /api/v1/alerts  ─►  em_alerts (dedup by fingerprint)
  policy guard)  ───────────────────┘                              │
                                                                   ├─►  em_alert_events (activity log + lifecycle)
UI / API consumers  ◄── GET /summary, /, /{uid}, /{uid}/activity ──┘
lifecycle:  POST /{uid}/acknowledge | /resolve | /dismiss | /assign
```

- **Detectors** run at **upload** (ingest guard), **after cognify**
  (`EM_ALERTS_SCAN_ON_COGNIFY`), and **on demand / schedule**
  (`POST /api/v1/alerts/scan`). See **§3** for the full trigger model and **§8**
  for product-spec coverage gaps.
- **Metrics** (`GET /api/v1/metrics`, `server/metrics.py`) compute CQI, trust,
  freshness, and health in parallel — mostly **read-only today**; §8.3 tracks
  which spec alerts still need metric-threshold detectors.
- **External detectors** (PII scanner, hallucination eval, policy guard) feed
  alerts straight in via `POST /api/v1/alerts` — matching the Figma sources
  ("Presidio scanner", "GxP-Policy-Guard", retrieval agents).
- **Dedup**: a non-null `fingerprint` collapses repeated detections onto one
  row, bumping `occurrences` + `last_seen` instead of inserting duplicates.

## 2. Detector coverage

| Type | Status | Needs vectors? | Needs graph? | How it's produced |
|---|---|---|---|---|
| `stale_content` | **Implemented** (collection-level) | **Yes** | **No** | Built-in detector: collection's last successful build older than `EM_ALERTS_STALE_DAYS` |
| `duplicate` | **Implemented** (graph + semantic) | **No, then yes** | **Partial** (structural dup **yes**; semantic `semdup` **no**) | Built-in detector over the graph JSON: redundant entity nodes within a collection (`graph.entity_label_collision`), same source document ingested twice into one collection (`graph.document_intra_collection`), and same source document across collections (`graph.document_cross_collection`). **Semantic near-duplicate chunks** (cosine ≥ `EM_ALERTS_SEMDUP_THRESHOLD`) run at cognify via the upstream `/api/v1/chunks/duplicates` wrapper (`server/alerts/semdup.py`); only clusters cross the wire. Scoped to single-collection scans (post-cognify or `POST /scan` with `collection` set). Cross-collection structural dup needs a full sweep (`collection=None`) |
| `hallucination` | Stub | **Yes** | **Partial** (chunk retrieval **no**; graph-RAG path **yes**) | Needs retrieval-eval + LLM judge; feed via `POST /alerts` |
| `pii_flag` | **Implemented** (config-driven) | **No, then yes** | **No, then yes** | Pluggable scanner (`server/alerts/pii.py`). Runs **at upload on raw text** (ingest guard) AND **at cognify** over graph node `label` + `description`. Today: dependency-free **regex/heuristic** recognizers (email, US SSN, Luhn-checked credit card, phone, IPv4, AWS key). **Permanent plan: Microsoft Presidio** — swap in via `EM_ALERTS_PII_SCANNER=presidio` with no detector change (falls back to regex until installed). Disable via `EM_ALERTS_PII_ENABLED=false`. See §3 for the upload vs cognify split |
| `policy` | **Implemented** (config-driven) | **No, then yes** | **No, then yes** (`low_trust` only) | **Upload (Phase 1):** Common Policy Engine (`Policy-Service/`, `EM_POLICY_ENGINE_ENABLED=true`) evaluates templates snapshotted at collection create; EM maps results to alerts via `server/alerts/policy_mapper.py`. **Fallback:** built-in `server/alerts/policy.py` when CPE disabled. `low_trust` still runs **at cognify** via built-in engine until Phase 2. Disable via `EM_ALERTS_POLICY_ENABLED=false`. See §3 and `docs/common_policy_engine_api.md` |

Stubs are documented no-ops in `detectors.py`; implement their `run()` when the
capability lands. Until then the create API is the integration point.

**Rich detail on built-in alerts:** the built-in detectors (`stale_content`,
`duplicate`, `pii_flag`, `policy`) don't just set a title/severity — they
populate the full detail contract deterministically from data EM already has:
`ai_summary`, multiple
`key_signals`, an `rca` block (`summary` + `confidence` + `contributing_factors`
+ `evidence`), a `remediation` block (`runbook_title` + `runbook_steps` +
`suggested_actions`), and `ownership.runbook`/`escalation_policy`. They also tag
every per-collection alert with a stable `correlation_id`
(`em:collection:<name>`); the detail endpoint uses it to surface sibling alerts
as `related_alerts` without the detector needing to know their uids. A real
owner/on-call is filled in only when a human runs `POST /{uid}/assign`.

**Why `duplicate` is split:** EM's primary view is the upstream graph JSON (id/label/
type/file_path/description — chunk text and embeddings are stripped from the graph
payload). That is enough for *structural* duplication (entities, documents).
*Semantic* near-duplicate **chunks** need the vector store; EM delegates that to
the upstream `/api/v1/chunks/duplicates` wrapper at cognify time rather than
pulling embeddings into EM.

## 3. Detection flow & scheduling

Detection is **two-phase by design** — checks run at the *earliest* point their
signal is available, not all bunched at cognify:

| Detector / rule | Phase | Needs vectors? | Needs graph? | Why |
|---|---|---|---|---|
| `policy` · `banned_filetype` | **Upload** | **No** | **No** | extension is known at upload (can block) |
| `policy` · `restricted_document` | **Upload** | **No** | **No** | filename is known at upload |
| `pii_flag` (raw text of text-like files) | **Upload** | **No** | **No** | catch PII *before* it's embedded |
| `duplicate` (entities / intra / cross) | **Cognify** | **Yes** | **Yes** | structural — entity/document nodes in graph JSON |
| `duplicate` (semantic chunks) | **Cognify** | **Yes** | **No** | cosine clustering over chunk embeddings only |
| `policy` · `low_trust` | **Cognify** | **Yes** | **Yes** | trust uses entity density from the graph |
| `stale_content` | **Scan / scheduler** | **Yes** | **No** | time since last successful cognify (job metadata) |

### Phase A — at file upload (pre-cognify)

`POST /collections/{id}/files` runs the **ingest guard**
(`server/alerts/ingest_guard.py`) on the **raw upload** before anything is sent
upstream / embedded. It reuses the same pluggable `policy` + `pii` engines. The
enforcement **action is config-driven** (no hard-coded route):
`off | alert | block | block_alert`.

```
POST /collections/{id}/files
  └─ ingest_guard.scan_upload(collection, [(filename, bytes, content_type), …])
       ├─ governance (filename): banned_filetype / restricted_document
       │      → EM_ALERTS_UPLOAD_POLICY_ACTION  (default block_alert)
       └─ pii (raw text, text-like files only): EM_ALERTS_PII_TEXT_EXTENSIONS
              → EM_ALERTS_UPLOAD_PII_ACTION       (default alert = allow + alert)
  → alerts created (best-effort); if any BLOCK rule fired → HTTP 422, nothing ingested
```

Binary formats (pdf/docx/…) need text extraction, so upload-time PII covers
**text-like files only** for now — full coverage is the Presidio-at-ingest path.

### Phase B — detection triggers (post-graph)

There are **two triggers today** (no in-process time scheduler yet):

**1. Event-driven — after a successful cognify** (automatic, gated by
`EM_ALERTS_SCAN_ON_COGNIFY`):

```
POST /collections/{id}/cognify
  └─ background task: upstream.cognify() → improve() → status "succeeded"
       └─ if EM_ALERTS_ENABLED and EM_ALERTS_SCAN_ON_COGNIFY:
            service.run_scan(collection=<this one>, types=None)   # all detectors
```

Wired in `server/routers/collections.py`. It is **scoped to the just-built
collection**, so it catches `stale_content`, `duplicate` (intra-collection),
`pii_flag`, `policy` for that collection. **Cross-collection duplicates need a
full sweep** (`collection=None`), which only the on-demand scan does.

**2. On-demand — manual** (`POST /api/v1/alerts/scan`, body `{collection?, types?}`):

```
service.run_scan(collection=None → ALL, types=None → all detectors)
  └─ detectors.run_detectors() → for each draft: service.create_alert()
       └─ dedup on `fingerprint` → bump occurrences + last_seen (no duplicate rows)
```

Because every detection is **idempotent via `fingerprint`**, re-scanning as
often as you like is safe — it never spams duplicate alerts.

### Why time-based scheduling matters

The on-cognify trigger does not cover **time-dependent** signals:

- `stale_content` only becomes true as days pass *with no new event* — a
  collection built today is fine, but 91 days later nothing re-evaluates it
  unless someone re-cognifies or calls `/scan`.
- **Cross-collection** duplicate detection needs an all-collections sweep.
- PII/policy **config changes** (new patterns, vocab) don't apply to
  already-built collections until a re-scan.

### Scheduling today (no code change)

Run a periodic sweep with any external scheduler (cron, k8s CronJob, Task
Scheduler, Airflow) hitting the existing endpoint:

```bash
# every night at 02:00 — full sweep, all detectors
0 2 * * *  curl -fsS -X POST http://localhost:8095/api/v1/alerts/scan \
             -H "Content-Type: application/json" -d '{}'
```

### Future: in-process scheduler (design, not yet implemented)

A lightweight asyncio task started in the app lifespan (`server/main.py`) that
calls `run_scan(collection=None)` on an interval. Proposed config (all new):

| Setting | Suggested default | Role |
|---|---|---|
| `EM_ALERTS_SCHEDULER_ENABLED` | `false` | turn the periodic sweep on/off (off = no surprise background load) |
| `EM_ALERTS_SCAN_INTERVAL_SECONDS` | `86400` | sweep cadence (24h) |
| `EM_ALERTS_SCHEDULER_RUN_ON_STARTUP` | `true` | do one sweep at boot |
| `EM_ALERTS_SCHEDULER_JITTER_SECONDS` | `60` | spread to avoid hammering the upstream graph API |
| `EM_ALERTS_SCHEDULER_TYPES` | _(all)_ | optionally limit, e.g. `stale_content,duplicate` |

Two design points to settle before building it:

1. **Multi-worker safety.** Default `EM_UVICORN_WORKERS=1` → one scheduler
   instance (fine). With >1 workers each would run its own loop; dedup makes
   that *harmless but wasteful*, so add a Postgres advisory-lock leader guard.
2. **Re-open semantics.** `create_alert` currently bumps
   `occurrences`/`last_seen` but does **not** reopen a `resolved` alert when the
   problem recurs. Decide whether a scheduled re-detection should reopen.

## 4. Lifecycle & SLA

- **Status** (the simple lifecycle requested): `open → acknowledged → resolved | dismissed`.
- **Stage** (richer, for the status screen): `opened → triaged → acknowledged →
  assigned → in_remediation → mitigated → resolved → post_mortem`, assembled
  from the event log.
- **SLA**: `acknowledge` and `resolve` SLAs are computed from `first_seen` +
  `ack_sla_seconds` / `resolve_sla_seconds`. State is `on_track | breached | met | n/a`.

Every transition writes an `em_alert_events` row (the activity log).

## 5. API contract

Base: `/api/v1/alerts`. All bodies/responses are JSON.

### GET `/summary`
Dashboard cards + breakdowns.
```json
{
  "cards": { "open_alerts": 7, "hallucination_risk_pct": 8.2, "pii_detections": 1, "stale_content_pct": 14.3 },
  "total": 7,
  "by_type": { "hallucination": 3, "stale_content": 1, "duplicate": 1, "pii_flag": 1, "policy": 1 },
  "by_severity": { "high": 2, "medium": 3, "low": 2 },
  "by_status": { "open": 6, "acknowledged": 1 }
}
```

### GET `/`  (list + filters)
Query params: `type`, `severity`, `status`, `source` (substring), `collection`,
`limit` (1–1000, default 100), `offset`.
```json
[
  { "uid": "H1", "title": "…", "type": "hallucination", "type_label": "Hallucination",
    "severity": "high", "priority": "P2", "status": "open",
    "source_agent": "Trackwise-CAPA-Summarizer", "collection": "Banking & Finance",
    "detected_at": "2026-06-18T…", "occurrences": 14 }
]
```

### POST `/`  (create / ingest)  → `201`
Used by detectors **and** external systems. Body = `AlertCreate` (see
`models.py`); minimum is `type` + `title`. Provide `fingerprint` for dedup.
Returns the full `AlertDetail`. Example (PII from Presidio):
```json
{ "type": "pii_flag", "title": "PHI entity detected in audit pack",
  "severity": "high", "source_agent": "Presidio scanner",
  "detector_rule": "pii.phi.detector", "document": "Veeva_eSig_Audit_Pack.pdf",
  "collection": "Veeva Vault", "fingerprint": "pii:veeva:eSig" }
```

### GET `/{uid}`  (detail)
Full object: identification/classification, AI summary + blast radius,
`key_signals[]`, `ownership`, `rca`, `remediation` (runbook steps + suggested
actions), `related_alerts[]`, `tags[]`, `sla`, and `lifecycle[]`.

### Lifecycle transitions (all return updated `AlertDetail`)
- POST `/{uid}/acknowledge` — body `{ actor?, actor_kind?, note? }`
- POST `/{uid}/resolve` — body `{ actor?, actor_kind?, note? }`
- POST `/{uid}/dismiss` — body `{ actor?, actor_kind?, note? }`
- POST `/{uid}/assign` — body `{ owner_team?, on_call?, actor?, actor_kind? }`

### Activity log
- GET `/{uid}/activity?actor_kind=system|ai|human|integration` → `AlertEvent[]`
- POST `/{uid}/activity` — body `{ actor?, actor_kind?, action?, message }` → `201`

### Runbook step
- POST `/{uid}/runbook/{step_id}?done=true|false` → updated `AlertDetail`

### Detectors & demo
- POST `/scan` — body `{ collection?, types? }` → `{ drafts, created, deduped, uids }`
- POST `/seed?reset=true|false` — create the Figma sample alerts (incl. detailed `H1`)

## 6. Configuration (env)

| Setting | Default | Meaning |
|---|---|---|
| `EM_ALERTS_ENABLED` | `true` | mount the module + create tables |
| `EM_ALERTS_SCAN_ON_COGNIFY` | `true` | run built-in detectors after a successful cognify |
| `EM_ALERTS_STALE_DAYS` | `90` | stale-content detector threshold |
| `EM_ALERTS_ACK_SLA_SECONDS` | `1800` | default acknowledge SLA (30m) |
| `EM_ALERTS_RESOLVE_SLA_SECONDS` | `14400` | default resolve SLA (4h) |
| `EM_ALERTS_PII_ENABLED` | `true` | run the PII detector (set `false` to disable) |
| `EM_ALERTS_PII_SCANNER` | `regex` | scanner backend: `regex` (built-in) or `presidio` (permanent plan; falls back to `regex` until installed) |
| `EM_ALERTS_PII_ENTITIES` | _(all)_ | active recognizers, comma-separated: `email,us_ssn,credit_card,phone,ip_address,aws_access_key`. Empty = all |
| `EM_ALERTS_POLICY_ENABLED` | `true` | run the policy detector (set `false` to disable) |
| `EM_ALERTS_POLICY_ENGINE` | `rules` | engine: `rules` (built-in) or `external` (permanent plan; falls back to `rules` until wired) |
| `EM_ALERTS_POLICY_RULES` | _(all)_ | active rules, comma-separated: `restricted_document,banned_filetype,low_trust`. Empty = all |
| `EM_ALERTS_POLICY_RESTRICTED_PATTERNS` | `confidential,restricted,secret` | case-insensitive substrings; a document basename containing any is flagged |
| `EM_ALERTS_POLICY_BANNED_EXTENSIONS` | _(none)_ | disallowed file extensions (no dot), e.g. `exe,zip,bin`. Empty = `banned_filetype` is a no-op |
| `EM_ALERTS_POLICY_MIN_TRUST` | `0` | flag built collections with trust below this; `0` disables `low_trust` |
| `EM_ALERTS_SCAN_ON_UPLOAD` | `true` | run the pre-cognify ingest guard at file upload |
| `EM_ALERTS_UPLOAD_POLICY_ACTION` | `block_alert` | governance action at upload: `off`/`alert`/`block`/`block_alert` |
| `EM_ALERTS_UPLOAD_PII_ACTION` | `alert` | PII action at upload: `off`/`alert`/`block`/`block_alert` |
| `EM_ALERTS_PII_TEXT_EXTENSIONS` | `txt,md,csv,json,log,…` | extensions scanned for PII at upload (binaries deferred to Presidio) |
| `EM_METRICS_CHUNK_TYPES` | `documentchunk,textchunk,chunk` | graph node `type`s treated as chunks (backend-agnostic; used by the duplicate detector + metrics) |
| `EM_METRICS_DOCUMENT_TYPES` | `document,textdocument,pdfdocument,audiodocument,imagedocument` | graph node `type`s treated as documents; everything else is an entity |
| `EM_ALERTS_SEMDUP_ENABLED` | `true` | cognify-time semantic near-duplicate detection (upstream wrapper) |
| `EM_ALERTS_SEMDUP_THRESHOLD` | `0.92` | cosine threshold for near-duplicate chunks |
| `EM_ALERTS_SEMDUP_MIN_CHARS` | `80` | ignore shorter chunks (headers/boilerplate) |
| `EM_ALERTS_SEMDUP_MAX_CHUNKS` | `2000` | safety cap per collection (pairwise cost) |

> The two `EM_METRICS_*_TYPES` knobs let a **non-cognee memory backend** keep
> the graph-level duplicate detector (and metrics) working without code
> changes — just map its node-type vocabulary here (or normalise it inside the
> backend adapter's `get_graph_json`).

## 7. Figma screen → API mapping

| Screen | Endpoint(s) |
|---|---|
| Alerts list + filter bar + cards | `GET /summary`, `GET /` |
| Alert detail (identification, AI summary, key signals, ownership/SLA, related) | `GET /{uid}` |
| Activity log | `GET /{uid}/activity` (+ `POST` to add notes) |
| Root cause analysis | `rca` block of `GET /{uid}` |
| AI remediation + runbook | `remediation` block + `POST /{uid}/runbook/{step}` |
| Alert status (lifecycle + SLA) | `lifecycle` + `sla` of `GET /{uid}` |
| Acknowledge / Resolve buttons | `POST /{uid}/acknowledge`, `POST /{uid}/resolve` |

## 8. Product specification gap assessment

This section maps the **enterprise alert specification** (ingestion throughput,
freshness, CQI, trust, pipeline health, PII risk, uniqueness, policy) to what
EM implements today. Use it to plan detector work and to explain to the UI team
which alerts are live vs pending.

**Legend:** **Done** = alert detector exists · **Partial** = signal or metric
exists, alert incomplete · **Missing** = not built · **External** = feed via
`POST /api/v1/alerts`

**Needs vectors?** — *can this run on the uploaded file alone, or does cognify
have to run first?*

| Value | Meaning |
|---|---|
| **No** | Uploaded file — bytes, filename, or upload-time metadata. Cognify not required. |
| **Yes** | Cognify required (embeddings and/or graph). Upload alone is not enough. |
| **No, then yes** | Part at upload on raw files; part only after cognify. |

**Needs graph?** — *does this use the entity/relationship graph, or only raw
upload / chunk embeddings?*

| Value | Meaning |
|---|---|
| **No** | Raw upload, upload metadata, or chunk embeddings (Milvus) only. Works on `vector`-routed docs. |
| **Yes** | Entity graph required — nodes, edges, entity counts from cognify (`vector_graph` docs). Meaningless on strict `vector`-only collections. |
| **No, then yes** | Upload phase needs no graph; cognify phase reads graph node text or graph-derived metrics. |
| **Partial** | Sub-signals split: some need graph, some need only embeddings or raw. |

### 8.1 Requirement matrix

| Source area | Alert (spec name) | Spec severity | Status | Needs vectors? | Needs graph? | When it should fire |
|---|---|---|---|---|---|---|
| **Ingestion throughput** | Zero Ingestion (net = 0 in N days) | Medium | **Missing** | **No** | **No** | **Scan** (rolling window) |
| | High Failure Rate (>20% / 7d) | High | **Missing** | **No** | **No** | **Upload** (per file) + **Scan** (aggregate) |
| | Duplicate Surge | Medium | **Partial** | **No, then yes** | **Partial** (hash **no**; structural **yes**; semantic **no**) | **Upload** + **Cognify** |
| **Knowledge freshness** | High Stale Document Rate (RD+GP, auto-remove) | Critical | **Missing** | **No** | **No** | **Scan** (per doc) |
| | Freshness Score Critical Drop (>20 vs last week) | High | **Missing** | **Yes** | **No** | **Scan** (weekly snapshot) |
| **CQI** | CQI Below Healthy Threshold (<60) | Critical | **Partial** | **Yes** | **Yes** | **Cognify** + **Scan** |
| | Low Metadata Coverage (<70%) | Medium | **Missing** | **No** | **No** | **Upload** + **Scan** |
| | Low Extraction Coverage (<60%) | Medium | **Partial** | **Yes** | **Yes** | **Cognify** |
| **Trust score** | Trust Score High (60–80) | Medium | **Missing** | **Yes** | **Yes** | **Cognify** + **Scan** |
| | Trust Score Critical (<60) | Critical | **Partial** | **Yes** | **Yes** | **Cognify** (`policy.low_trust` when `EM_ALERTS_POLICY_MIN_TRUST` set) |
| | High Unknown Source Ratio (>40%) | High | **Missing** | **No** | **No** | **Upload** + **Scan** |
| **Collection health** | Pipeline Failed | Critical | **Partial** | **Yes** | **No** | **Cognify** (immediate on fail) |
| | Processing Stuck / Timeout (>2h) | Critical | **Missing** | **Yes** | **No** | **Scan** (watchdog while `running`) |
| **PII risk score** | Critical PII Risk (>1000) | Critical | **Partial** | **No, then yes** | **No, then yes** | **Upload** + **Cognify** |
| | High PII Risk (500–1000) | High | **Partial** | **No, then yes** | **No, then yes** | same |
| **Knowledge uniqueness** | Uniqueness Score Critical (<60%) | High | **Partial** | **Yes** | **No** | **Cognify** |
| **Orphan / graph** | Zero Entity Extraction | Medium | **Partial** | **Yes** | **Yes** | **Cognify** |
| **Policy** | Policy Violation Detected | Critical | **Partial** | **No, then yes** | **No, then yes** (`low_trust` only) | **Upload** + **Cognify** |
| | Policy Contradiction (exception vs alert) | Medium | **Missing** | **No, then yes** | **No, then yes** | **Upload** / **Cognify** |
| **Other** | Hallucination | varies | **Stub** | **Yes** | **Partial** | **External** (`POST /alerts`) |

**Summary (today):** ~0 alerts fully match the spreadsheet end-to-end · ~8
**Partial** · ~11 **Missing** · hallucination remains external-only.

**Graph required (won't work on `vector`-only collections):** CQI, trust,
extraction coverage, zero entity extraction, structural duplicates, cognify-time
PII, `low_trust` policy. **Embeddings only (no graph):** semantic duplicate
(`semdup`), uniqueness. **Raw upload only:** filename policy, upload PII, hash
dup, metadata/source coverage, zero ingestion.

### 8.2 ADD vs cognify vs scan — when to alert

Alerts should fire at the **earliest phase** the signal exists:

| Signal category | Needs vectors? | Needs graph? | Upload / ADD | Cognify | Scan (scheduled) |
|---|---|---|---|---|---|
| File type / filename policy | **No** | **No** | **Yes** (can block) | — | Re-scan on policy change |
| PII in raw text | **No** | **No** | **Yes** (text-like files) | — | — |
| PII in extracted graph text | **Yes** | **Yes** | — | **Yes** | — |
| Upload failure / size / format | **No** | **No** | **Yes** (record + alert) | — | Aggregate failure rate |
| Content-hash duplicate | **No** | **No** | **Yes** (upstream dedup + EM log) | — | — |
| Structural duplicate (entities/docs) | **Yes** | **Yes** | — | **Yes** | Cross-collection on full scan |
| Semantic duplicate chunks | **Yes** | **No** | — | **Yes** (`semdup`) | — |
| Entity / graph extraction | **Yes** | **Yes** | — | **Yes** | — |
| CQI / trust / connectivity | **Yes** | **Yes** | — | **Yes** (post-graph) | Week-over-week deltas |
| Uniqueness (chunk dedup) | **Yes** | **No** | — | **Yes** | — |
| Per-document freshness (RD+GP) | **No** | **No** | — | — | **Yes** (daily) |
| Collection freshness score drop | **Yes** | **No** | — | — | **Yes** (weekly) |
| Zero ingestion / stale collection | **No** | **No** | — | — | **Yes** (daily) |
| Cognify failed / stuck | **Yes** | **No** | — | **Yes** (on fail) | **Yes** (watchdog) |
| Metadata coverage | **No** | **No** | **Yes** (validate on upload) | — | **Yes** |

### 8.3 Metrics plane vs alert thresholds

`GET /api/v1/metrics` (`server/metrics.py`) computes scores that the spec
treats as alert inputs, but **most are not wired to detectors yet**:

| Metric | Needs vectors? | Needs graph? | Implemented formula (today) | Spec gap |
|---|---|---|---|---|
| **CQI** | **Yes** | **Yes** | `w₁×extraction + w₂×connectivity + w₃×richness` (default 0.3/0.4/0.3 via `EM_METRICS_QUALITY_WEIGHTS`) | Spec uses 0.35/0.35/0.30 and includes **freshness** as a fourth dimension; EM uses **richness** instead of freshness inside CQI. Returns 0 / meaningless without entity graph. |
| **Trust** | **Yes** | **Yes** | `70 + min(25, 1.5 × entities/documents)` when cognify succeeded | Spec: **40% source reliability + 30% freshness + 30% connectivity**. Returns **0** until cognify succeeds. |
| **Freshness** | **Yes** | **No** | Collection-level buckets: fresh / aging / stale from last cognify age | Spec: **per-document** refresh days + grace period + auto-remove |
| **Health** | **Yes** | **Partial** (`review` when entities=0 needs graph; `failed`/`pending` do not) | `failed` / `active` / `review` / `pending` from cognify status + entity count | Spec: pipeline failed + processing timeout as **first-class alerts** |
| **Stats** (docs/chunks/entities/edges) | **Yes** | **Partial** (chunks **no**; entities/edges **yes**) | Derived from upstream graph JSON node types (`EM_METRICS_*_TYPES`) | Entity/edge stats are 0 without graph; chunk counts need embeddings only |
| **Uniqueness** (planned) | **Yes** | **No** | Not computed yet; `semdup` finds duplicate **chunk** clusters at cognify | Spec: `unique_chunks / total_chunks × 100` |

**Design rule for new work:** metric-threshold detectors should call the same
pure functions in `server/metrics.py` — do not duplicate formulas inside
`detectors.py`.

### 8.4 Go / No-Go governance (spec vs today)

The product spec assigns **Go**, **Go with Review**, and **No-Go** per alert.
EM today has **severity + lifecycle** (`open → acknowledged → resolved`) but
**no collection-level access gate** tied to alerts (except upload **block** on
policy/PII via ingest guard).

| Spec posture | EM today | Target |
|---|---|---|
| **No-Go** | Upload `block_alert` only | Also block agent access when CQI < 60, trust < 60, critical PII score, pipeline failed — via `em_collections.governance_state` = `blocked` |
| **Go with Review** | Manual acknowledge in UI | Auto `requires_review=true` on medium/high severities |
| **Go** | Default | — |

## 9. Target architecture (enhanced)

Current planes:

```
Upload (ingest_guard) ──► em_files + upstream /add
Cognify ──► upstream graph/vectors ──► run_scan (scoped detectors)
Scan/cron ──► run_scan (all collections, time-based detectors)
Metrics GET ──► read-only scores (not yet driving most alerts)
```

**Target** adds three persistence layers so ingestion and lifecycle alerts can
match the spec without overloading `em_alerts`:

```
┌─────────────────────────────────────────────────────────────────┐
│ Phase A — Upload                                                 │
│  POST /files → ingest_guard → em_ingest_events (new)           │
│              → em_documents registry (new, per-doc RD/GP/source)   │
└────────────────────────────┬────────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ Phase B — Cognify                                                │
│  cognify → metric snapshot (new: em_metric_snapshots weekly)     │
│         → MetricThresholdDetector (CQI, trust, uniqueness)       │
│         → existing duplicate / pii / policy detectors              │
└────────────────────────────┬────────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ Phase C — Scan / scheduler                                       │
│  EM_ALERTS_SCHEDULER_ENABLED → run_scan on interval              │
│  zero-ingestion, failure-rate, stale-doc, stuck-cognify, WoW drop │
└────────────────────────────┬────────────────────────────────────┘
                             ▼
                    em_alerts (fingerprint dedup)
                    em_alert_events (lifecycle)
```

**Illustrative new tables** (not implemented yet):

- `em_ingest_events` — `(collection, filename, event, reason, at)` where
  `event ∈ {uploaded, duplicate, failed, cognify_ok, cognify_fail}`
- `em_documents` — per-doc: `hash`, `name`, `source_system`, `uploaded_at`,
  `refresh_days`, `grace_period_days`, `next_review_date`, `auto_remove_at`
- `em_metric_snapshots` — weekly `cqi`, `trust`, `freshness_score`,
  `uniqueness_pct` per collection for week-over-week alerts

**Suggested new `AlertType` values** (or use `detector_rule` + `sub_type` on
existing types to avoid UI enum churn):

| Type | Maps to spec rows |
|---|---|
| `ingestion_throughput` | Zero ingestion, high failure rate |
| `freshness_document` | Per-doc RD+GP, freshness score drop |
| `quality_index` | CQI, extraction coverage, uniqueness |
| `trust_score` | Trust bands, unknown source ratio |
| `pipeline_health` | Failed, stuck timeout |
| `metadata` | Low metadata coverage |
| `policy_contradiction` | Exception overrides alert |

## 10. Implementation backlog

Prioritised work to close the spec gap. P0 items reuse code that already exists.

| Priority | Item | Effort | Unblocks |
|---|---|---|---|
| **P0** | Alert on `cognify_status=failed` (hook in `collections.py`) | Small | Pipeline Failed |
| **P0** | `MetricThresholdDetector`: CQI < `EM_ALERTS_CQI_MIN` (default 60) | Small | CQI Below Healthy Threshold |
| **P0** | Watchdog: `cognify_status=running` and elapsed > 2h | Small | Processing Stuck |
| **P0** | Alert when cognify succeeded and `entities == 0` | Small | Zero Entity Extraction |
| **P1** | `em_ingest_events` + counters on upload success/fail/duplicate | Medium | Zero Ingestion, High Failure Rate, Duplicate Surge (upload) |
| **P1** | In-process scheduler (`EM_ALERTS_SCHEDULER_*`, §3) | Small | All time-based rules |
| **P1** | Trust bands detector using extended `metrics.trust_score()` | Medium | Trust High / Critical |
| **P2** | Per-document freshness (RD+GP) + auto-remove job | Large | High Stale Document Rate |
| **P2** | `em_metric_snapshots` + WoW freshness drop alert | Medium | Freshness Score Critical Drop |
| **P2** | PII weighted risk score `Σ(count × weight)` with 500/1000 bands | Medium | PII Risk alerts |
| **P2** | Uniqueness % from semdup + graph stats | Medium | Uniqueness Score Critical |
| **P3** | Metadata coverage vs `metadata_schema` on upload | Medium | Low Metadata Coverage |
| **P3** | `em_policy_exceptions` + contradiction detector | Large | Policy Contradiction |
| **P3** | `source_system` required field + unknown-source % | Medium | High Unknown Source Ratio |
| **P4** | Go/No-Go: `governance_state` on collection | Medium | Agent access gating |

## 11. Quick start

```bash
# 1. start EM (needs Postgres + upstream cognee)
python start_server.py
# 2. seed demo alerts
curl -X POST "http://localhost:8095/api/v1/alerts/seed?reset=true"
# 3. open the UI → "Alerts" tab, or:
curl "http://localhost:8095/api/v1/alerts/summary"
curl "http://localhost:8095/api/v1/alerts?type=hallucination&status=open"
curl "http://localhost:8095/api/v1/alerts/H1"
```
