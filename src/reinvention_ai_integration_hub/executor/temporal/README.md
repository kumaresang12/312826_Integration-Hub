# Temporal Execution Backend

Durable, fault-tolerant journey execution powered by
[Temporal](https://temporal.io).

## Table of Contents

1. [Overview](#overview)
2. [Implementation](#implementation)
3. [Infrastructure](#infrastructure)
4. [Local Setup](#local-setup)
5. [Production Deployment](#production-deployment)

---

## Overview

The Temporal backend is an opt-in replacement for the default in-process
executor. It provides durable execution guarantees, automatic retries, crash
recovery, and per-tenant isolation — all without changing the interface seen by
the rest of the application.

Toggle it with a single environment variable:

```bash
EXECUTOR_BACKEND=temporal   # enable Temporal
EXECUTOR_BACKEND=local      # revert to in-process executor (default)
```

No code changes are needed. `JourneyBuilderService` reads `EXECUTOR_BACKEND` at
startup and selects either `ExecutionOrchestrator` (local) or
`TemporalExecutionStreamHelper` (Temporal) transparently.

---

## Implementation

### How Execution Is Achieved

Journey execution through Temporal follows this sequence:

```
JourneyBuilderService
        │
        │  EXECUTOR_BACKEND=temporal
        ▼
TemporalExecutionStreamHelper          ← same interface as local ExecutionOrchestrator
        │
        │  1. normalise plan (PlanNormalizer)
        │  2. start workflow  (TemporalClientWrapper.start_execution)
        │                        → workflow_id: journey-{tenant_id}-{execution_id}
        │                        → task queue:  ih-tasks-{tenant_id}
        │  3. poll query handlers every 2 s
        │     GET /query/get_events    → new SSE events
        │     GET /query/get_status    → "running" | "completed" | "failed"
        │  4. yield SSE strings to caller until status terminal
        ▼
    SSE → Canvas UI
```

#### Component Breakdown

| File               | Role                                                                                                  |
| ------------------ | ----------------------------------------------------------------------------------------------------- |
| `workflow.py`      | `@workflow.defn JourneyExecutionWorkflow` — orchestrates step execution with configurable concurrency |
| `activities.py`    | `@activity.defn resolve_and_execute_step` — resolves agent from metadata, calls `ExecuteStepActivity` |
| `client.py`        | `TemporalClientWrapper` — singleton client; starts workflows, queries events and status               |
| `worker.py`        | `EmbeddedTemporalWorker` — asyncio background task inside ih-server; polls task queues                |
| `stream_helper.py` | `TemporalExecutionStreamHelper` — bridges Temporal query polling to SSE strings                       |
| `errors.py`        | `classify_step_failure` — maps exceptions to structured failure categories                            |

#### Workflow Internals (`workflow.py`)

`JourneyExecutionWorkflow` receives a serialised `NormalizedPlan` and executes
each step by scheduling `resolve_and_execute_step` as a Temporal activity.

Key decisions:

- **Concurrency limiting** — `MAX_CONCURRENT_ACTIVITIES` (default `1`,
  controlled by `EXECUTOR_MAX_CONCURRENT_ACTIVITIES`) throttles how many steps
  run simultaneously. Default is 1 (sequential) because the agent backend cannot
  handle parallel load.
- **Fail-fast** — on the first step failure the `_abort_flag` is set; remaining
  steps are skipped and recorded as `skipped`.
- **Query handlers** — the workflow exposes `get_events()` and `get_status()` so
  the stream helper can poll without blocking the workflow.
- **Activity IDs** — every activity gets a human-readable ID derived from the
  step name (e.g. `step-1_Legacy-Assessment`) for clean Temporal UI labelling.
- **Retry policy** — 3 attempts, exponential back-off starting at 1 s, capped at
  30 s. Non-retryable errors (validation failures, missing configs) skip retries
  immediately.

#### Activity Internals (`activities.py`)

`resolve_and_execute_step` is the sole Temporal activity. It:

1. Deserialises the step dict back into a `NormalizedStep`.
2. Builds a `ResolvedAgent` from `agent_metadata` carried in the step payload —
   **no database lookup at execution time**.
3. Fetches tenant config once per tenant per worker process (cached in
   `_tenant_config_cache`).
4. Instantiates and calls `ExecuteStepActivity` — the same business logic used
   by the local executor.
5. Returns a serialised `StepResult` dict.

#### SSE Streaming (`stream_helper.py`)

`TemporalExecutionStreamHelper` is a drop-in replacement for
`ExecutionOrchestrator`. Its `execute_and_stream()` async generator:

1. Normalises the plan and starts the workflow.
2. Emits an `execution_start` SSE event immediately.
3. Enters a polling loop (interval controlled by
   `EXECUTOR_SSE_POLL_INTERVAL_MS`, default `2000 ms`):
   - Calls `get_events()` query on the running workflow.
   - Converts any new `StepEvent` objects to SSE strings and yields them.
   - Checks `get_status()` — exits the loop when `completed` or `failed`.
4. Emits a final `execution_complete` or `execution_failed` SSE event.

#### Per-Tenant Task Queues

Each tenant gets an isolated task queue (`ih-tasks-{tenant_id}`). A fallback
queue (`ih-tasks-default`) handles any unmatched work.

Benefits:

- **Isolation** — one tenant's slow steps do not delay another tenant.
- **Scalability** — additional workers can be targeted at specific tenant
  queues.
- **Observability** — filter by queue name in the Temporal UI to scope
  debugging.

#### Local → Temporal Component Mapping

| Local Component          | Temporal Equivalent                              | Notes                                                |
| ------------------------ | ------------------------------------------------ | ---------------------------------------------------- |
| `ExecuteStepActivity`    | `resolve_and_execute_step` `@activity.defn`      | Same business logic, wrapped with Temporal decorator |
| `StepExecutor.execute()` | `JourneyExecutionWorkflow.run()`                 | Sequential + fail-fast loop                          |
| `ExecutionOrchestrator`  | `TemporalExecutionStreamHelper`                  | Same `execute_and_stream()` interface                |
| `on_step_event` callback | `@workflow.query get_events()`                   | SSE polling replaces in-process callback             |
| In-memory step results   | Temporal event history                           | Survives process crashes and restarts                |
| Manual try/except retry  | `RetryPolicy` (3 attempts, exponential back-off) | Automatic, configurable                              |

---

## Infrastructure

### Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│  ih-server  (FastAPI)                                            │
│                                                                  │
│  ┌──────────────────────┐   ┌──────────────────────────────────┐ │
│  │ JourneyBuilderService│   │ EmbeddedTemporalWorker           │ │
│  │                      │   │  (asyncio background task)       │ │
│  │ EXECUTOR_BACKEND?    │   │                                  │ │
│  │  ├─ local  → old     │   │  polls per-tenant task queues:   │ │
│  │  └─ temporal → new   │   │   ih-tasks-{tenant_id}           │ │
│  └──────────┬───────────┘   │   ih-tasks-default               │ │
│             │               └──────────────┬─────────────────── ┘ │
│             │                              │                     │
│  ┌──────────▼───────────┐   ┌──────────────▼─────────────────┐  │
│  │TemporalExecutionStre-│   │ JourneyExecutionWorkflow        │  │
│  │  amHelper            │   │  (sequential step loop,         │  │
│  │  (SSE polling loop)  │   │   fail-fast, abort flag)        │  │
│  │  2 s poll interval   │   │                                 │  │
│  └──────────┬───────────┘   │  resolve_and_execute_step       │  │
│             │               │  (Temporal activity)            │  │
│  ┌──────────▼───────────┐   └─────────────────────────────────┘  │
│  │TemporalClientWrapper │   ← starts workflows / queries         │
│  │  (gRPC singleton)    │     events & status                    │
│  └──────────┬───────────┘                                        │
└─────────────┼────────────────────────────────────────────────────┘
              │  gRPC  (port 7233)
┌─────────────▼────────────────────────────────────────────────────┐
│  Temporal Server  (temporalio/auto-setup:1.25.0)                  │
│  Temporal UI      (temporalio/ui:2.28.0  →  port 8088)           │
│  PostgreSQL       (postgres:16-alpine    →  port 5433)           │
└──────────────────────────────────────────────────────────────────┘
```

### What Runs Where

| Component                  | Where it runs                         | Notes                                    |
| -------------------------- | ------------------------------------- | ---------------------------------------- |
| `TemporalClientWrapper`    | Inside ih-server                      | Singleton created at FastAPI startup     |
| `EmbeddedTemporalWorker`   | Inside ih-server                      | asyncio task; no separate process        |
| `JourneyExecutionWorkflow` | Worker thread (inside ih-server)      | Dispatched by Temporal server            |
| `resolve_and_execute_step` | Worker thread (inside ih-server)      | Same process, different thread pool      |
| Temporal Server            | Dedicated container / managed service | Receives gRPC calls from client + worker |
| Temporal UI                | Dedicated container / cloud service   | Read-only visibility into workflows      |
| PostgreSQL (Temporal)      | Dedicated container / managed DB      | Stores Temporal's workflow history       |

### Docker Compose Services (`docker-compose-temporal.yml`)

Three services are defined:

#### `temporal-postgresql`

- Image: `postgres:16-alpine`
- Dedicated database for Temporal's internal state (workflow history, task
  queues). **Separate from the Integration Hub's application database** (which
  uses port 5432).
- Exposed on port `5433` locally to avoid conflicts.
- Volume: `temporal-postgres-data` for persistence.

#### `temporal-server`

- Image: `temporalio/auto-setup:1.25.0`
- Runs the Temporal frontend, matching, history, and worker services in a single
  container (suitable for non-production and moderate production loads).
- Ports:
  - `7233` — gRPC frontend (used by client and worker)
  - `7234` — HTTP frontend
  - `7235` — Admin interface
- Connects to `temporal-postgresql` via the `temporal-net` bridge network.
- Volume: `temporal-data` for internal Temporal state.

#### `temporal-ui`

- Image: `temporalio/ui:2.28.0`
- Web UI exposed at `http://localhost:8088`.
- Points at `temporal-server:7233` via the shared bridge network.
- Provides workflow search, event history inspection, and manual workflow
  management.

### How It Connects to the Big Picture

1. **ih-server startup** — `start_service.py` detects
   `EXECUTOR_BACKEND=temporal`, instantiates `TemporalClientWrapper`, connects
   it to the Temporal server, then starts `EmbeddedTemporalWorker` as an asyncio
   background task.
2. **Inbound journey request** — Canvas sends a message; `JourneyBuilderService`
   detects approval and calls
   `TemporalExecutionStreamHelper.execute_and_stream()`.
3. **Workflow start** — `TemporalClientWrapper` submits
   `JourneyExecutionWorkflow` to the Temporal server on the tenant's task queue.
4. **Dispatch** — the Temporal server places workflow and activity tasks on the
   queue; `EmbeddedTemporalWorker` picks them up in the same ih-server process.
5. **Execution** — `resolve_and_execute_step` calls out to the agent via LiteLLM
   / MCP; results are recorded in Temporal's PostgreSQL-backed event history.
6. **SSE delivery** — the stream helper polls `get_events()` every 2 s and
   forwards each new event as an SSE string to Canvas in real time.
7. **Crash recovery** — if ih-server restarts mid-execution, Temporal replays
   the workflow history; already-completed activities are not re-run.

---

## Local Setup

### Prerequisites

- Podman (or Docker) with Compose support
- `EXECUTOR_BACKEND=temporal` in your `.env`

### Steps

```bash
# 1. Start Temporal infrastructure
cd packages/integration-hub/src/reinvention_ai_integration_hub/executor/temporal
podman-compose -f docker-compose-temporal.yml up -d

# 2. Verify containers are healthy
podman ps --filter name=temporal

# 3. Set environment variables in packages/integration-hub/.env
EXECUTOR_BACKEND=temporal
EXECUTOR_TEMPORAL_ADDRESS=localhost:7233
EXECUTOR_TEMPORAL_NAMESPACE=default
EXECUTOR_TASK_QUEUE=ih-tasks-default

# 4. Start ih-server as normal — Temporal client and worker start automatically
# 5. Open Temporal UI
open http://localhost:8088
```

### Reverting to Local Executor

```bash
EXECUTOR_BACKEND=local   # or remove the variable entirely
```

No Temporal infrastructure needed. The server starts normally with the original
in-process executor.

---

## Production Deployment

This section covers what you need to know when deploying the Temporal-backed
integration hub as a hosted service.

### Temporal Server Options

You have two choices for running the Temporal server in production:

| Option             | Description                                                                              |
| ------------------ | ---------------------------------------------------------------------------------------- |
| **Temporal Cloud** | Managed SaaS — no infrastructure to run; connect via a namespace + API key               |
| **Self-hosted**    | Deploy `temporalio/server` (not `auto-setup`) with a production-grade PostgreSQL cluster |

For a managed deployment, Temporal Cloud is recommended to avoid the operational
overhead of maintaining Temporal's own persistence layer.

#### Temporal Cloud Connection

Replace the local address and add mTLS credentials:

```bash
EXECUTOR_TEMPORAL_ADDRESS=<namespace>.tmprl.cloud:7233
EXECUTOR_TEMPORAL_NAMESPACE=<your-namespace>.<account-id>
EXECUTOR_TEMPORAL_TLS_CERT=/run/secrets/temporal-tls-cert
EXECUTOR_TEMPORAL_TLS_KEY=/run/secrets/temporal-tls-key
```

The `TemporalClientWrapper` must be updated to pass the TLS config when
connecting.

#### Self-Hosted Temporal

Replace the single-container `auto-setup` image with individual service
containers (or Helm charts for Kubernetes), backed by a managed PostgreSQL
instance (e.g. RDS, Cloud SQL, or Azure Database for PostgreSQL).

Required services: `temporal-frontend`, `temporal-history`, `temporal-matching`,
`temporal-worker`. Each can scale independently.

### Application Container

The ih-server container image already contains the embedded worker; no separate
worker container is needed.

Build and push:

```bash
# Build
docker build -t <registry>/<org>/ih-server:<tag> \
  -f packages/integration-hub/Dockerfile \
  packages/integration-hub

# Push
docker push <registry>/<org>/ih-server:<tag>
```

### Required Environment Variables

All variables can be injected via a secrets manager (e.g. Secrets Manager,
Parameter Store, Kubernetes Secrets, or Vault).

```bash
# Temporal connection
EXECUTOR_BACKEND=temporal
EXECUTOR_TEMPORAL_ADDRESS=<temporal-host>:7233
EXECUTOR_TEMPORAL_NAMESPACE=default           # or your production namespace

# Task queue (default fallback queue; tenant queues are derived automatically)
EXECUTOR_TASK_QUEUE=ih-tasks-default

# Concurrency tuning (adjust to match agent backend capacity)
EXECUTOR_MAX_CONCURRENT_ACTIVITIES=1          # per-workflow concurrency


# SSE poll interval (ms) — increase under high load to reduce query pressure
EXECUTOR_SSE_POLL_INTERVAL_MS=2000

# Application database (Integration Hub, not Temporal)
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/journey_builder
```

### Database

| Database                                 | Purpose                       | Recommended managed service          |
| ---------------------------------------- | ----------------------------- | ------------------------------------ |
| Temporal persistence (port 5433 locally) | Workflow history, task queues | Managed PostgreSQL or Temporal Cloud |

### Health Checks

The ih-server exposes its own health endpoint. Additionally verify Temporal
connectivity on startup by checking logs for:

```
Connected to Temporal server at <address>
Starting Temporal workers on N task queue(s): ...
```

If Temporal is unreachable at startup, the worker will fail to start and the
server will fall back to logging errors on the first execution attempt. Consider
adding a startup probe that validates `TemporalClientWrapper.is_connected`.

### Scaling

- **ih-server replicas** — each replica starts its own embedded worker. Multiple
  replicas increase activity throughput proportionally.
- **Per-tenant queues** — each tenant queue gets its own worker per replica,
  providing natural horizontal scaling.
- **Workflow concurrency** — `EXECUTOR_MAX_CONCURRENT_ACTIVITIES` controls how
  many steps inside a single workflow run in parallel. Keep at `1` unless the
  agent backend is known to handle concurrent requests safely.
- **Worker concurrency** — `EXECUTOR_WORKER_MAX_CONCURRENT_ACTIVITIES` controls
  how many activities a single worker executes simultaneously across all
  workflows.

### Observability

- **Temporal UI** — deploy `temporalio/ui` as a separate internal-only service.
  Set `TEMPORAL_ADDRESS` to the production Temporal frontend address.
- **Metrics** — Temporal server exports Prometheus metrics on port `9090` by
  default. Scrape these alongside application metrics.
- **Workflow search** — use `workflow_id` (format:
  `journey-{tenant_id}-{execution_id}`) to locate a specific execution in the
  Temporal UI or via `tctl`/`temporal` CLI.

### Secrets and TLS

- Store `DATABASE_URL`, Temporal TLS certificates, and API keys in your secrets
  manager. Mount them as environment variables or files at container startup.
- Do **not** bake secrets into the container image.
- For Temporal Cloud, the TLS cert and key must be mounted at the paths
  referenced by `EXECUTOR_TEMPORAL_TLS_CERT` and `EXECUTOR_TEMPORAL_TLS_KEY`.

### Deployment Checklist

- [ ] Temporal server (Cloud or self-hosted) is reachable from the application
      subnet
- [ ] PostgreSQL instance for Temporal persistence is provisioned and accessible
- [ ] Integration Hub database schema applied (`schema.sql`)
- [ ] All required environment variables set in secrets manager
- [ ] Container image built and pushed to registry
- [ ] Service deployment updated with new image tag
- [ ] Health check confirms `Connected to Temporal server` in logs
- [ ] Temporal UI accessible to the operations team (internal network only)
- [ ] Prometheus scraping Temporal metrics (optional but recommended)
