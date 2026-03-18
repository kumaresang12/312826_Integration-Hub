# Journey Executor

Sequential execution engine for agent-matched journey plans.

## Overview

The executor takes an agent-matching payload (output from the agent matching
process), normalizes it into an execution plan, resolves agents from the
database, and executes each step sequentially by invoking the matched agent.

**What Was Built:**

- Complete execution pipeline from agent-matched plans to SSE event streams
- 7 production components (~1,800 lines) with clean separation of concerns
- Database-backed agent registry with fallback logic
- SSE streaming integration for real-time Canvas UI updates
- Temporal-ready architecture for future migration
- Full test suite with standalone validation

## Quick Start

### Run the Test Suite

Verify the executor works correctly:

```bash
# From packages/integration-hub/
DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/journey_builder \
PYTHONPATH=src python -m executor.test_integration
```

**Expected output:**

```
✅ PASS: normalizer
✅ PASS: agent_resolver
✅ PASS: stream_helper
✅ PASS: approval_detection
✅ PASS: event_formatting

🎉 All tests passed!
```

### See Live Execution Flow

Watch the complete SSE event stream that Canvas will receive:

```bash
# From packages/integration-hub/
DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/journey_builder \
./test_executor_dryrun.py
```

**Shows:**

- Real-time SSE events (8 events for a 3-step plan)
- Exact JSON format sent to Canvas
- Step execution timing and outputs
- Complete execution lifecycle

## Components

### 1. **Models** (`models.py`)

Domain types for the executor:

- `NormalizedStep` - A single executable step with embedded agent_metadata
- `NormalizedPlan` - Ordered list of steps
- `ResolvedAgent` - Agent config for execution (constructed from agent_metadata)
- `StepResult` - Outcome of executing a step
- `StepEvent` - SSE event for streaming
- `ExecutionResult` - Final execution outcome

### 2. **Normalizer** (`normalizer.py`)

Transforms agent-matching payload → `NormalizedPlan`:

- Extracts complete agent metadata from matching payload
- Embeds agent configuration directly in NormalizedStep
- Eliminates need for runtime database lookups

```python
normalizer = PlanNormalizer()
plan = normalizer.normalize(matching_payload)
```

### 3. **Activity** (`activity.py`)

Unit of work that executes one step:

- `Activity` - Abstract base class (Temporal-compatible)
- `ExecuteStepActivity` - Calls agent via MCPConnector

When migrating to Temporal, add `@activity.defn` decorator.

### 4. **Step Executor** (`step_executor.py`)

Sequential plan walker (becomes `@workflow.defn` in Temporal):

- Constructs ResolvedAgent from step's agent_metadata
- No database lookups during execution
- Direct mapping from payload to agent invocation

```python
executor = StepExecutor(tenant_config)

async def on_event(event: StepEvent):
    # Stream event to client
    pass

result = await executor.execute(
    plan=normalized_plan,
```

    tenant_id="tenant123",
    on_step_event=on_event,

)

````

### 6. **Execution Orchestrator** (`execution_orchestrator.py`)
Bridges executor to SSE streaming:
```python
helper = ExecutionOrchestrator(tenant_config, tenant_id)

async for sse_event in helper.execute_and_stream(matching_payload):
    yield sse_event  # Stream to client
````

## Usage Example

```python
from executor import (
    PlanNormalizer,
    StepExecutor,
    ExecutionOrchestrator,
)
from models.tenant_config import TenantConfig

# 1. Setup
tenant_config = TenantConfig(...)

# 2. Execute a plan
helper = ExecutionOrchestrator(tenant_config, "tenant123")

# 3. Stream execution events
async for sse_event in helper.execute_and_stream(matching_payload):
    print(sse_event)  # SSE-formatted events
```

## Event Types

Execution emits these SSE events:

- `execution_start` - Execution begins
- `step_started` - Step execution starts
- `step_completed` - Step completes successfully
- `step_failed` - Step fails
- `execution_complete` - All steps completed
- `execution_failed` - Execution failed

**SSE Event Format:**

All events follow this structure:

```
data: {"type": "event_type", "timestamp": "...", "message": "...", ...}

```

**Example: Step Completed**

```json
{
  "type": "step_completed",
  "timestamp": "2026-02-09T23:04:08.106952",
  "message": "Completed step: Analyze customer requirements",
  "step": {
    "step_id": "step-1",
    "step_number": "Step: 1",
    "name": "Analyze customer requirements",
    "matched_agent_id": "single-agent-001",
    "matched_agent_name": "Universal AI Agent"
  },
  "result": {
    "step_id": "step-1",
    "status": "success",
    "output": "✅ Analysis complete...",
    "error": null,
    "duration_ms": 2341,
    "agent_used": "single-agent-001"
  }
}
```

**Typical Event Sequence:**

1. `execution_start`
2. For each step:
   - `step_started`
   - `step_completed` OR `step_failed`
3. `execution_complete` OR `execution_failed`

For a 3-step plan, Canvas receives 8 events total.

## Database Setup

The executor requires the `agent_registry` table:

```bash
# Load schema into journey_builder database
cd packages/integration-hub
PGPASSWORD=postgres123 psql -h localhost -U postgres -d journey_builder -f schema.sql
```

**Verify setup:**

```bash
PGPASSWORD=postgres123 psql -h localhost -U postgres -d journey_builder \
  -c "SELECT agent_id, agent_name, is_active FROM agent_registry;"
```

**Expected output:**

```
     agent_id     |     agent_name     | is_active
------------------+--------------------+-----------
 single-agent-001 | Universal AI Agent | t
```

**Tables created:**

- `ih_tenant_configs` - Tenant configurations (LiteLLM proxy URLs, settings)
- `agent_registry` - Agent registrations with skills and capabilities

**Database Connection:**

- Default: `postgresql://postgres:postgres@localhost:5432/journey_builder`
- Override via `DATABASE_URL` environment variable

## Execution Backend

The executor supports **dual-mode execution** controlled by the `EXECUTOR_BACKEND`
environment variable:

| `EXECUTOR_BACKEND` | Description |
|---|---|
| `local` (default) | In-process executor – no extra infrastructure required |
| `temporal` | Durable workflow-based executor via Temporal |

Set `EXECUTOR_BACKEND=local` (or omit it entirely) to run the original in-process
executor. Set `EXECUTOR_BACKEND=temporal` to enable durable execution — see
[`temporal/README.md`](temporal/README.md) for full setup and deployment details.

## Integration with Journey Builder

The executor hooks into the existing `/v1/chat/completions/stream` endpoint:

1. User creates a journey plan (via LLM conversation)
2. Agent matching produces the `matches[]` payload
3. User says "proceed" or "yes"
4. `JourneyBuilderService` detects approval
5. Executor runs: normalize → resolve → execute
6. Events stream back through the same SSE channel

No new endpoints needed.

## Testing & Validation

**Unit Tests:**
- `test_integration.py` - Validates all executor components (normalizer, agent resolver, stream helper, approval detection, SSE formatting)
- Run via: `PYTHONPATH=src python -m executor.test_integration`
- 5 test scenarios covering the complete execution pipeline

**Integration Test:**
- `test_executor_dryrun.py` (in parent directory) - Simulates full execution flow
- Shows exact SSE events that Canvas will receive
- Includes realistic timing and agent outputs
- Run via: `./test_executor_dryrun.py` with DATABASE_URL set

**Test Script:**
- `run_executor_test.sh` - Automated test runner with environment validation

All tests validate the executor works correctly before JourneyBuilderService integration.
