# HUB-001: Temporal Cluster Deployment & Multi-Tenancy

## Story

As a Hub engineer, I want to validate that Temporal meets our durability and multi-tenancy requirements, so that we can commit to it as the workflow engine.

## Questions to Answer

- Can Temporal provide strong tenant isolation in a shared cluster?
- Can we achieve fast workflow recovery after pod failures?
- Can we run many concurrent workflows with acceptable resource footprint?
- Can we operate Temporal with reasonable effort, or should we use managed?

## Experiment

Deploy Temporal via Docker Compose. Create a multi-step workflow (tool → connector → aggregate). Kill worker pods mid-execution. Test concurrent workflows across multiple tenant namespaces.

## Acceptance Criteria

✅ **Workflows recover from pod restart without data loss**  
✅ **No cross-tenant data access possible**  
✅ **Concurrent workflows run with acceptable memory footprint**  
✅ **Deployment steps and resource requirements documented**

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- `kafka` folder must be sibling to `temporal-experiment` folder (for event emission)

### Step 1: Start Temporal Server

```powershell
cd spikes\temporal-experiment
docker-compose -f docker-compose-temporal.yaml up -d
```

Wait ~30 seconds for services to start.

**Services:**
- Temporal Server: `localhost:7233`
- Temporal UI: `http://localhost:8088`
- PostgreSQL: `localhost:5433`

### Step 2: Install Dependencies

```powershell
cd spikes\temporal-experiment\backend
pip install temporalio pydantic
```

### Step 3: Start Temporal Worker

```powershell
# In a new terminal
cd spikes\temporal-experiment\backend
python -m app.services.temporal_worker default skyhigh-tasks-default
```

Worker listens on task queue `skyhigh-tasks-default` for tenant `default`.

**Note:** For multi-tenant testing, start additional workers:
- `python -m app.services.temporal_worker default skyhigh-tasks-acme` (for tenant "acme")
- `python -m app.services.temporal_worker default skyhigh-tasks-contoso` (for tenant "contoso")

### Step 4: Run Test Workflow

```powershell
# In a new terminal
cd spikes\temporal-experiment\tests
python test_plan_execution.py
```

## Verify Acceptance Criteria

### 1. Workflow Recovery from Pod Restart

**Test:** Stop worker mid-execution, restart it, verify workflow continues.

```powershell
# Start a long-running workflow
cd spikes\temporal-experiment\tests
python test_plan_execution.py

# In another terminal, stop the worker
# Press Ctrl+C in worker terminal, then restart:
cd spikes\temporal-experiment\backend
python -m app.services.temporal_worker default skyhigh-tasks-default

# Workflow should resume from where it left off
```

**Expected:** Workflow state persisted in PostgreSQL, execution continues after restart.

### 2. Tenant Isolation

**Test:** Run workflows for different tenants, verify no cross-tenant access.

```powershell
# Start workers for different tenants (in separate terminals)
python -m app.services.temporal_worker default skyhigh-tasks-acme
python -m app.services.temporal_worker default skyhigh-tasks-contoso
python -m app.services.temporal_worker default skyhigh-tasks-default

# Each worker only processes tasks from its tenant's task queue
```

**Expected:** Each tenant has isolated task queue, no cross-tenant data access possible.

### 3. Concurrent Workflows

**Test:** Run multiple workflows concurrently, monitor resource usage.

```powershell
# Check resource usage
docker stats temporal-worker-default --no-stream

# Run multiple test workflows
cd spikes\temporal-experiment\tests
# Run test_plan_execution.py multiple times in parallel
```

**Expected:** Memory footprint scales reasonably with concurrent workflows.

### 4. Journey Worker (compiled manifests)

**JourneyWorkflow** runs compiled manifests (from `manifest-schema-compilation`) on task queue `journey-executor`. It emits to `skyhigh.manifest.events.v1`; Control Tower subscribes only to that topic.

**Start journey worker:**
```powershell
cd spikes\temporal-experiment\backend
python -m app.services.temporal_worker_journey
```
Or use the `temporal-worker-journey` service in `docker-compose-temporal.yaml`.

**Run a compiled journey:**
```powershell
# Compile first (in manifest-schema-compilation): python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/compiled.json
cd spikes\temporal-experiment\backend
python run_journey.py --compiled-json path\to\compiled.json [--wait]
```
See `run_journey.py --help`. For HITL, send `human_approval_signal` via Temporal UI (`http://localhost:8088`).

### 5. Integration with Kafka (manifest events only)

The **Plan** workflow no longer emits to Kafka. Only **JourneyWorkflow** (manifest) emits, to `skyhigh.manifest.events.v1`. See `spikes/kafka/README.md`.

**Quick test:**
1. Start Kafka and create topic `skyhigh.manifest.events.v1`, register `manifest_event.avsc`
2. Start Control Tower: `python spikes/kafka/consumer/control_tower_consumer.py`
3. Start journey worker and run a compiled journey; events appear in Control Tower

## Complete End-to-End Setup Guide

This guide walks through the complete setup from scratch to run a compiled journey manifest with Kafka event emission. Use this for any compiled manifest (linear, branching, looping, hitl, etc.).

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- `kafka` folder must be sibling to `temporal-experiment` folder
- Bash terminal (Git Bash or WSL)

### Step-by-Step Instructions

#### Terminal 1: Start Kafka + Schema Registry

```bash
cd spikes/kafka
docker-compose -f docker-compose-kafka.yaml up -d
```

**Wait ~30 seconds** for services to start. Verify:
```bash
docker ps | grep kafka
```

**Ports:**
- Kafka: `localhost:9092`
- Schema Registry: `http://localhost:8081`
- Kafka UI: `http://localhost:8089`

---

#### Terminal 2: Create Kafka Topic and Register Schema

**Create topic:**
```bash
cd spikes/kafka
bash scripts/create_topics.sh
```

**Register schema:**
```bash
cd spikes/kafka
bash scripts/register_schemas.sh
```

**Verify schema registered:**
```bash
curl -s http://localhost:8081/subjects
# Should show: ["skyhigh.manifest.events.v1-value"]
```

---

#### Terminal 3: Start Temporal Server (Docker Compose)

```bash
cd spikes/temporal-experiment
docker compose -f docker-compose-temporal.yaml up
```

**Wait ~30 seconds** for Temporal to be ready. Verify:
- Temporal UI: `http://localhost:8088`
- Temporal Server: `localhost:7233`

**Note:** The journey worker (`temporal-worker-journey`) starts automatically in Docker Compose. No need to start it separately.

---

#### Terminal 4: Start Control Tower Consumer

```bash
cd spikes/kafka
python consumer/control_tower_consumer.py
```

**Verify:** Consumer should log "Control Tower consumer started. Press Ctrl+C to stop."

Leave this running to see events from journey executions.

---

#### Terminal 5: Compile and Run Journey

**Step 5a: Compile a manifest**

```bash
cd spikes/manifest-schema-compilation
python -m compiler.cli compile manifests/<manifest-name>.json --output compiled_outputs/compiled.json
```

**Examples:**
- `manifests/linear_example.json`
- `manifests/branching_example.json`
- `manifests/looping_example.json`
- `manifests/hitl_example.json`

**Step 5b: Run the compiled journey**

```bash
cd spikes/temporal-experiment/backend
python run_journey.py --compiled-json ../../manifest-schema-compilation/compiled_outputs/compiled.json --wait
```

**Optional flags:**
- `--tenant-id <id>` - Set tenant ID (default: "default")
- `--trace-id <id>` - Set trace ID (default: auto-generated)
- `--workflow-id <id>` - Set workflow ID (default: "journey-{journey_id}")
- `--wait` - Wait for workflow completion and print result

**Verify:**
- Terminal 4 (Control Tower) should show events: `journey.started`, `step.started`, `step.completed`, `journey.completed`
- Temporal UI (`http://localhost:8088`) should show the workflow execution

---

### Quick Reference: Terminal Assignments

| Terminal | Service | Command |
|----------|---------|---------|
| 1 | Kafka + Schema Registry | `cd spikes/kafka && docker-compose -f docker-compose-kafka.yaml up -d` |
| 2 | Topic + Schema Setup | `cd spikes/kafka && bash scripts/create_topics.sh && bash scripts/register_schemas.sh` |
| 3 | Temporal Server | `cd spikes/temporal-experiment && docker compose -f docker-compose-temporal.yaml up` |
| 4 | Control Tower | `cd spikes/kafka && python consumer/control_tower_consumer.py` |
| 5 | Compile + Run | Compile manifest, then run journey |

---

### Verification Checklist

Before running a journey, verify:

- [ ] **Kafka running:** `docker ps | grep kafka-broker`
- [ ] **Schema Registry:** `curl -s http://localhost:8081/subjects` shows `skyhigh.manifest.events.v1-value`
- [ ] **Temporal UI accessible:** `http://localhost:8088`
- [ ] **Journey worker running:** Check Docker logs (`docker logs temporal-worker-journey`)
- [ ] **Control Tower consumer running:** Terminal 4 shows "Control Tower consumer started"

---

### Running Different Manifest Types

Replace `<manifest-name>` in Step 6a with:

- **Linear:** `linear_example.json`
- **Branching:** `branching_example.json`
- **Looping:** `looping_example.json`
- **HITL (Human-in-the-Loop):** `hitl_example.json`

For HITL manifests, you'll need to approve steps via Temporal UI (`http://localhost:8088`) - look for pending workflows and send the `human_approval_signal`.

---

### Troubleshooting

**Kafka connection errors:**
- Ensure Kafka is running: `docker ps | grep kafka`
- Check ports: Kafka on `9092`, Schema Registry on `8081`
- Wait ~30 seconds after starting Kafka before creating topics

**Temporal connection errors:**
- Ensure Temporal is running: `docker ps | grep temporal` or check `temporal server start-dev`
- Verify port `7233` is accessible
- If using Docker Compose, wait for healthcheck to pass (workers wait for Temporal to be healthy)

**Journey worker not processing:**
- Verify worker is running and connected (check logs)
- Ensure task queue matches: `journey-executor`
- Check Temporal UI for workflow status

**No events in Control Tower:**
- Ensure Control Tower consumer is running (Terminal 4)
- Verify topic exists: `docker exec kafka-broker /usr/bin/kafka-topics --list --bootstrap-server localhost:9092`
- Check journey worker logs for Kafka connection errors: `docker logs temporal-worker-journey`
- Verify schema is registered: `curl -s http://localhost:8081/subjects`

**Workflow execution errors:**
- Check Temporal UI for workflow history and errors
- Verify compiled JSON is valid: `python -m compiler.cli validate manifests/<manifest>.json`
- Check journey worker logs for activity execution errors

---

**Implementation:**
- `backend/app/services/temporal_workflow.py` - `PlanExecutionWorkflow` (plan-based; no Kafka)
- `backend/app/services/temporal_activities.py` - Plan step activities
- `backend/app/services/temporal_worker.py` - Plan worker (`skyhigh-tasks-*`)
- `backend/app/services/temporal_client.py` - Client for starting plan workflows

**Journey (compiled manifests):**
- `backend/app/services/journey_workflow.py` - `JourneyWorkflow`
- `backend/app/services/journey_activities.py` - execute_tool, handle_step_error, wait_for_human_approval
- `backend/app/services/manifest_event_activities.py` - `emit_manifest_event` (Kafka)
- `backend/app/services/temporal_worker_journey.py` - Journey worker (`journey-executor`)
- `backend/run_journey.py` - CLI to run a compiled journey

### Tenant Isolation

**Task Queue Isolation:**
- Each tenant has dedicated task queue: `skyhigh-tasks-{tenant_id}`
- Workers poll only their tenant's queue
- No shared state between tenants

**Namespace Support:**
- Currently using `default` namespace with task queue isolation
- Can be extended to use separate namespaces per tenant

## Troubleshooting

**Worker can't connect:**
- Check Temporal is running: `docker ps | grep temporal`
- Verify port 7233 is accessible
- Check worker logs for connection errors

**Workflows not executing:**
- Verify worker is running and connected
- Check task queue name matches between client and worker
- Verify workflow is registered: Check Temporal UI at `http://localhost:8088`

**Pod failure recovery:**
- Workflow state is persisted in PostgreSQL
- Restart worker - workflows automatically resume
- Check Temporal UI for workflow history

## Related Documentation

- `IMPLEMENTATION_VERIFICATION.md` - Detailed verification of acceptance criteria
- `docker-compose-temporal.yaml` - Docker Compose configuration
- `helm/temporal-values.yaml` - Helm chart for Kubernetes deployment
- `k8s/worker-deployment.yaml` - Kubernetes worker deployments

## Integration with HUB-004 (Kafka)

**JourneyWorkflow** (manifest) emits to `skyhigh.manifest.events.v1` with correlation IDs: `tenant_id`, `journey_id`, `workflow_run_id`, `trace_id`, and `journey_type` (linear, branching, looping, hitl). The Plan workflow does not emit to Kafka. See `spikes/kafka/README.md`.
