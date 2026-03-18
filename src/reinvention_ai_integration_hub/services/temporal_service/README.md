# Temporal Service

Shared Temporal server infrastructure for the Integration Hub monorepo.

## Overview

This service owns the **Temporal server** (docker-compose) and the shared
**`TemporalClientWrapper`** singleton. Any service that wants to run activities
on Temporal connects through this service's client; each service owns its own
workflow/activity/worker definitions under its own `temporal/` sub-directory.

```
services/temporal_service/        ← YOU ARE HERE
  docker-compose.yml              ← Temporal server + UI + PostgreSQL
  client.py                       ← TemporalClientWrapper (shared connection)
  __init__.py                     ← singleton get/set helpers

executor/temporal/                ← executor's own activities & worker
  workflow.py                     ← JourneyExecutionWorkflow
  activities.py                   ← resolve_and_execute_step
  worker.py                       ← EmbeddedTemporalWorker (registers executor activities)
  stream_helper.py                ← SSE bridge

# Future pattern (not implemented yet):
# planner/temporal/               ← planner's own activities & worker
# agent_matcher/temporal/         ← agent-matcher's own activities & worker
```

## Starting the Temporal server

```bash
# From the integration-hub package root
podman-compose -f src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml up -d
```

Services started: | Container | Port | Purpose | |---|---|---| |
`temporal-postgresql` | 5433 | Temporal's own PostgreSQL (separate from IH DB
on 5432) | | `temporal-server` | 7233 (gRPC), 7234 (HTTP), 7235 (Admin) |
Temporal frontend | | `temporal-ui` | 8088 | Web UI (open http://localhost:8088)
|

## Enabling temporal execution

Set in `.env` (see `.env.example` for all available variables):

```env
EXECUTOR_BACKEND=temporal
EXECUTOR_TEMPORAL_ADDRESS=localhost:7233
EXECUTOR_TEMPORAL_NAMESPACE=default
```

The integration-hub server picks this up on startup and:

1. Connects `TemporalClientWrapper` to the server
2. Starts `EmbeddedTemporalWorker` (defined in `executor/temporal/`) to poll for
   executor tasks

## Adding a new service's activities (future pattern)

1. Create `<service>/temporal/activities.py` with `@activity.defn` functions
2. Create `<service>/temporal/worker.py` with an `EmbeddedTemporalWorker`
   variant
3. In `<service>/app.py` startup:

```python
from services.temporal_service import TemporalClientWrapper, set_temporal_client, set_temporal_worker
from <service>.temporal.worker import EmbeddedTemporalWorker

client = TemporalClientWrapper()
await client.connect(host=..., port=7233, namespace="default")
set_temporal_client(client)

worker = EmbeddedTemporalWorker()
await worker.start(client._client, tenant_ids=[...])
set_temporal_worker(worker)
```

The **same** docker-compose Temporal server handles all workers and activities
transparently — workers from different services each poll their own task queues.
