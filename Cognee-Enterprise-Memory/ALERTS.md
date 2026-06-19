# Alerts module — coverage & API contract

A separate alerts plane layered on top of Cognee Enterprise Memory. It is
**API-driven** (the production UI is built by another team; our `ui/index.html`
ships a reference Alerts tab that consumes the exact same endpoints).

- Code: `server/alerts/` (`models`, `store`, `detectors`, `service`, `seed`, `router`)
- Storage: Postgres, **`em` schema** (same DB as upstream Cognee), tables
  `em_alerts` + `em_alert_events`, reusing the shared asyncpg pool.
- Mounted at: `/api/v1/alerts/*` (only when `EM_ALERTS_ENABLED=true`, the default).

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

- **Detectors** run **on ingestion** (after a successful cognify, gated by
  `EM_ALERTS_SCAN_ON_COGNIFY`) and **on demand** (`POST /api/v1/alerts/scan`).
  See **§3 Detection flow & scheduling** for the full trigger model and how to
  schedule periodic sweeps.
- **External detectors** (PII scanner, hallucination eval, policy guard) feed
  alerts straight in via `POST /api/v1/alerts` — matching the Figma sources
  ("Presidio scanner", "GxP-Policy-Guard", retrieval agents).
- **Dedup**: a non-null `fingerprint` collapses repeated detections onto one
  row, bumping `occurrences` + `last_seen` instead of inserting duplicates.

## 2. Detector coverage

| Type | Status | How it's produced |
|---|---|---|
| `stale_content` | **Implemented** (collection-level) | Built-in detector: collection's last successful build older than `EM_ALERTS_STALE_DAYS` |
| `duplicate` | **Implemented** (graph-level) | Built-in detector over the graph JSON: redundant entity nodes within a collection (`graph.entity_label_collision`), same source document ingested twice into one collection (`graph.document_intra_collection`), and same source document across collections (`graph.document_cross_collection`). Semantic near-duplicate **chunks** (cosine ≥ τ) are **out of scope** — EM never receives chunk embeddings/text, so feed those via `POST /alerts` from an upstream detector |
| `hallucination` | Stub | Needs retrieval-eval + LLM judge; feed via `POST /alerts` |
| `pii_flag` | **Implemented** (config-driven) | Pluggable scanner (`server/alerts/pii.py`). Runs **at upload on raw text** (ingest guard) AND **at cognify** over graph node `label` + `description`. Today: dependency-free **regex/heuristic** recognizers (email, US SSN, Luhn-checked credit card, phone, IPv4, AWS key). **Permanent plan: Microsoft Presidio** — swap in via `EM_ALERTS_PII_SCANNER=presidio` with no detector change (falls back to regex until installed). Disable via `EM_ALERTS_PII_ENABLED=false`. See §3 for the upload vs cognify split |
| `policy` | **Implemented** (config-driven) | Pluggable governance engine (`server/alerts/policy.py`). Filename rules (`restricted_document`, `banned_filetype`) run **at upload** (ingest guard, can block); `low_trust` runs **at cognify** (metric). **Permanent plan: external governance engine** (OPA / GxP-Policy-Guard) via `EM_ALERTS_POLICY_ENGINE=external` — swaps in with no detector change (falls back to built-in `rules` until ready). Disable via `EM_ALERTS_POLICY_ENABLED=false`. See §3 |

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

**Why `duplicate` is split:** EM only sees the upstream graph JSON (id/label/
type/file_path/description — chunk text and embeddings are stripped) and a
query-driven `/search`. That's enough for *structural* duplication (entities,
documents) but not for *semantic* chunk dedup, which requires the vector store
that only the upstream service can reach.

## 3. Detection flow & scheduling

Detection is **two-phase by design** — checks run at the *earliest* point their
signal is available, not all bunched at cognify:

| Detector / rule | Phase | Why |
|---|---|---|
| `policy` · `banned_filetype` | **Upload** | extension is known at upload (can block) |
| `policy` · `restricted_document` | **Upload** | filename is known at upload |
| `pii_flag` (raw text of text-like files) | **Upload** | catch PII *before* it's embedded |
| `duplicate` (entities / intra / cross) | **Cognify** | structural — needs the graph |
| `policy` · `low_trust` | **Cognify** | trust is a metric from the built graph |
| `stale_content` | **Scan / scheduler** | time-based, not an ingest event |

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

## 8. Quick start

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
