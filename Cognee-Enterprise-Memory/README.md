# Cognee Enterprise Memory

A lightweight, two-tier app that lets users **create collections** (datasets with rich metadata) and **visualise their knowledge graph** — talking **directly** to upstream Cognee over HTTP. No SDK calls, no intermediate proxy hop.

```
┌─────────────────────────┐
│  UI  (static index.html)│  tabs: Collections │ Knowledge Graph
└────────────┬────────────┘
             │  HTTP (JSON / multipart)
┌────────────▼────────────┐
│  FastAPI server         │  /api/v1/collections/*  /health
│  - local metadata store │  data/collections.json
│  - httpx client → upstream
└────────────┬────────────┘
             │  HTTP + JWT (auto-registered service account)
┌────────────▼────────────┐
│  Upstream Cognee (8091) │  /add  /cognify  /datasets  /visualize  /auth/*
└─────────────────────────┘
```

## Why this exists

`Cognee-Service` proxies upstream Cognee. For enterprise-memory use-cases we don't need that extra hop — we want our app to own the **collection metadata** (description, visibility, document types, metadata schema) **and** talk directly to upstream for the heavy lifting (ingestion, cognify, graph). Anything from `Cognee-Service` worth reusing lives inline in `server/upstream.py`.

## Layout

```
Cognee-Enterprise-Memory/
├── README.md
├── requirements.txt
├── .env.example
├── start_server.py
├── server/
│   ├── __init__.py
│   ├── config.py            # env-driven settings
│   ├── main.py              # FastAPI app, lifespan, static mount
│   ├── store.py             # local JSON registry of collection metadata
│   ├── upstream.py          # direct httpx client → upstream Cognee (JWT auto-login + retries + graph extraction)
│   └── routers/
│       ├── __init__.py
│       └── collections.py   # create/read/delete + upload + cognify + loadgraph
└── ui/
    └── index.html           # single-file two-tab UI
```

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| `GET`    | `/health`                                       | liveness + upstream URL |
| `POST`   | `/api/v1/collections`                           | **create collection** (metadata only) |
| `GET`    | `/api/v1/collections`                           | **list collections** (joined with upstream status) |
| `GET`    | `/api/v1/collections/{name}`                    | read one collection |
| `DELETE` | `/api/v1/collections/{name}`                    | delete local metadata (upstream Cognee data is NOT touched) |
| `POST`   | `/api/v1/collections/{name}/files`              | upload one+ files (multipart, field `files`) → upstream `/add` |
| `POST`   | `/api/v1/collections/{name}/cognify`            | build/refresh knowledge graph → upstream `/cognify` |
| `GET`    | `/api/v1/collections/{name}/graph?max_nodes=N`  | **loadgraph** — JSON `{subgraph:{nodes,edges},…}` for the D3 viz |
| `GET`    | `/api/v1/collections/{name}/graph/html`         | raw upstream visualize HTML (iframe fallback) |

### Create-collection payload

```json
{
  "name": "retail_banking_kyc",
  "description": "KYC compliance rules, onboarding…",
  "visibility": "private",
  "document_types": ["mixed"],
  "metadata_fields": [
    { "key": "title", "required": true, "source": "system" },
    { "key": "policy_id", "required": false, "source": "tenant" }
  ]
}
```

### Loadgraph response

Matches the shape the D3 UI consumes (and the existing `Cognee-CodeGraph` shape):

```json
{
  "subgraph": {
    "nodes": [{"id": "...", "label": "...", "type": "...", "file_path": "...", "description": "...", "role": "default"}],
    "edges": [{"source": "...", "target": "...", "type": "..."}]
  },
  "total_nodes_in_dataset": 123,
  "total_edges_in_dataset": 456
}
```

Internally `loadgraph` calls upstream `GET /api/v1/visualize?dataset_id=<uuid>` (HTML page), extracts the embedded `nodes` / `links` JS arrays, normalises them, and returns the canonical JSON. Use `/graph/html` if extraction fails for a non-standard upstream build.

## How upstream auth works

We talk to upstream as a **service-account user**. On the first call, the client:

1. tries `POST /api/v1/auth/login` (form-encoded)
2. on 4xx, registers via `POST /api/v1/auth/register`, then logs in again
3. caches the JWT for the process lifetime, refreshing once on a 401

Configure credentials via `COGNEE_UPSTREAM_AUTH_EMAIL` / `COGNEE_UPSTREAM_AUTH_PASSWORD` (`.env`). The email must contain a dot and cannot end in `.local`/`.localhost`/`.test`/`.invalid` — see comments in `.env.example`.

## Running

```powershell
# from this folder
pip install -r requirements.txt
Copy-Item .env.example .env       # then edit upstream URL/creds
python start_server.py
```

Open `http://localhost:8095/` — Collections tab on the left rail, Knowledge Graph tab to view any cognified collection.

## Notes

- The local JSON registry (`data/collections.json`) is the source of truth for **collection metadata** (description, doc types, metadata schema). Upstream Cognee tracks the **dataset payload** (files, chunks, graph) and is materialised lazily on the first `/files` upload.
- The viz is canvas-2D + D3 v7 force layout (Barnes-Hut θ=0.9) — comfortably handles a few hundred nodes at 60 fps.
- Filters in the graph sidebar: node type, edge type, min degree, hide isolated, labels-only.
