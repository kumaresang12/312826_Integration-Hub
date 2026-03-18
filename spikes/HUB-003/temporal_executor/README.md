# Temporal Executor for Journey Workflows

This module provides a Temporal-based executor for compiled journey manifests. It converts the DAG representation from the compiler into Temporal workflows and activities for durable, reliable execution.

## Overview

The Temporal executor takes a compiled journey (JSON output from the compiler) and executes it using Temporal workflows. This provides:

- **Durable execution**: Workflows survive restarts and failures
- **Human-in-the-loop support**: Built-in support for waiting on approvals
- **Retry logic**: Automatic retries for failed activities with exponential backoff
- **State management**: Temporal manages workflow state automatically
- **Observability**: Built-in visibility into workflow execution via Temporal Web UI
- **Journey type support**: Linear, branching, looping, and human-in-the-loop journeys

## Architecture

### Components

1. **Workflows** (`workflows.py`):
   - `JourneyWorkflow`: Main workflow that executes the compiled journey DAG
   - Recursive step execution with edge following
   - Handles step execution, branching, looping, and human approvals
   - Supports all journey types: linear, branching, looping, and HITL

2. **Activities** (`activities.py`):
   - `execute_tool_activity`: Executes individual step tools/actions
   - `wait_for_human_approval_activity`: Handles human approval steps
   - `handle_step_error_activity`: Error handling for failed steps
   - All activities include retry policies with exponential backoff

3. **Client** (`client.py`):
   - `JourneyExecutor`: Client for starting and managing workflow executions
   - `run_journey_from_file`: Convenience function to execute from file
   - `start_worker`: Function to start a Temporal worker process

4. **Config** (`config.py`):
   - `TemporalConfig`: Configuration for Temporal connection and timeouts
   - Supports environment variable configuration

5. **CLI** (`run_executor.py`):
   - Command-line interface for running workers and executing journeys
   - `worker` command: Start a Temporal worker
   - `execute` command: Execute a compiled journey

## Installation

### Prerequisites

- Python 3.8+
- Temporal CLI (for local development) or Temporal Cloud account

### Install Dependencies

```bash
cd temporal_executor
pip install -r requirements.txt
```

The `requirements.txt` includes:
- `temporalio>=1.8.0`: Temporal Python SDK
- `pydantic>=2.9.2`: Data validation (for compiler integration)
- `jsonschema==4.23.0`: JSON Schema validation (for compiler integration)

## Usage

### 1. Start Temporal Server

First, ensure Temporal server is running. The easiest way is using the Temporal CLI:

#### Option A: Using Temporal CLI (Recommended - No Docker Required)

1. **Install Temporal CLI** (if not already installed):
   - Download from: https://docs.temporal.io/cli
   - For Windows:
     - Chocolatey: `choco install temporal`
     - Scoop: `scoop install temporal`
     - Or download the Windows binary and add it to your PATH

2. **Start development server**:
   ```bash
   temporal server start-dev
   ```
   
   This starts:
   - **Temporal Server**: `localhost:7233` (default)
   - **Web UI**: `http://localhost:8233` (for monitoring workflows)
   - Uses in-memory storage (data lost on restart)

3. **For persistent storage** (optional):
   ```bash
   temporal server start-dev --db-filename temporal.db
   ```

The default configuration in this executor (`localhost:7233`) works with `temporal server start-dev` out of the box.

#### Option B: Using Docker

```bash
docker run -p 7233:7233 temporalio/auto-setup:latest
```

#### Option C: Temporal Cloud

Set environment variables:
- `TEMPORAL_HOST`: Your Temporal Cloud endpoint
- `TEMPORAL_PORT`: Usually `7233`

### 2. Start Worker

In one terminal, navigate to the `temporal_executor` directory and start the Temporal worker:

```bash
cd temporal_executor
python run_executor.py worker
```

The worker will:
- Connect to Temporal server
- Listen for workflow and activity tasks on the `journey-executor` task queue
- Execute journey workflows as they are started
- You can monitor its status in the Temporal Web UI at `http://localhost:8233`

**Note**: Keep this terminal running. The worker must be active to process workflow tasks.

### 3. Execute a Journey

In another terminal, execute a compiled journey.

First, compile a journey manifest using the compiler:

```bash
# From the project root (manifest-schema-compilation/)
python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/compiled.json
```

Then, execute the compiled journey using the Temporal executor:

```bash
# From the project root
cd temporal_executor
python run_executor.py execute ../compiled_outputs/compiled.json
```

You can also specify a custom workflow ID:

```bash
python run_executor.py execute ../compiled_outputs/compiled.json --workflow-id my-custom-journey-run
```

### 4. Programmatic Usage

You can also integrate the `JourneyExecutor` directly into your Python applications:

```python
import asyncio
import json
from pathlib import Path
from temporal_executor.client import JourneyExecutor
from temporal_executor.config import TemporalConfig

async def main():
    # Load compiled journey
    compiled_path = Path("../compiled_outputs/compiled.json")
    with open(compiled_path, "r") as f:
        compiled_journey = json.load(f)
    
    # Create executor
    config = TemporalConfig(host="localhost", port=7233)
    executor = JourneyExecutor(config)
    
    try:
        await executor.connect()
        
        # Start workflow
        workflow_id = f"journey-{compiled_journey['id']}"
        handle = await executor.start_workflow(compiled_journey, workflow_id)
        print(f"Started workflow: {workflow_id}")
        
        # Wait for result
        print("Waiting for workflow to complete...")
        result = await handle.result()
        
        print("\n" + "=" * 60)
        print("WORKFLOW EXECUTION RESULT")
        print("=" * 60)
        print(json.dumps(result, indent=2))
        print("=" * 60)
        
    except Exception as e:
        print(f"Execution failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await executor.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
```

## How It Works

### DAG to Workflow Conversion

The executor converts the compiled journey DAG into a Temporal workflow:

1. **Entry Step**: Workflow starts at the `entry_step_id` (or first step for linear journeys)
2. **Step Execution**: Each step is executed as an activity:
   - **Task steps**: Executed via `execute_tool_activity`
   - **Human steps**: Executed via `wait_for_human_approval_activity`
3. **Edge Following**: After each step, workflow follows edges based on:
   - Step execution result (`success`/`failed`)
   - Human approval decision (`approved`/`rejected`)
   - Conditional logic (switch cases)
   - Default `next` transitions
4. **Loop Handling**: 
   - **While loops**: Execute until condition is met or `maxIterations` reached
   - **ForEach loops**: Iterate over collections (placeholder implementation)
5. **Error Handling**: Failed steps can transition to error handler steps via `on_error` edges
6. **State Tracking**: Workflow maintains state of executed steps to prevent infinite loops

### Journey Type Support

- **Linear**: Sequential step execution following `next` edges
- **Branching**: Conditional execution based on step results and `conditions` edges
  - Supports `on_success`, `on_failure`, and `switch` conditions
- **Looping**: Iterative execution with `while` or `forEach` loops
  - Enforces `maxIterations` to prevent infinite loops
- **HITL (Human-in-the-Loop)**: Human approval steps with timeout and fallback handling
  - Supports approval/rejection decisions
  - Can transition to fallback steps on timeout

### Activity Execution Details

- **Multi-parameter activities**: Uses `args` tuple parameter for activities with multiple arguments
- **Timeouts**: All activities use `timedelta` objects for timeouts:
  - Task activities: 5 minutes default (`start_to_close_timeout`)
  - Human approval activities: 1 hour default
  - Error handling activities: 1 minute default
- **Retry Policy**: 
  - Maximum attempts: 3
  - Initial interval: 1 second
  - Backoff coefficient: 2.0 (exponential backoff)
  - Maximum interval: 60 seconds
  - All intervals use `timedelta` objects

### Workflow State Management

- **Executed Steps Tracking**: Workflow maintains a dictionary of executed steps to prevent re-execution
- **Step Results**: Each step execution returns a result dictionary with:
  - `status`: Execution status (`success`, `failed`, `pending`, etc.)
  - `step_id`: The step identifier
  - `output`: Step output data
  - `error`: Error message (if failed)
  - `decision`: Approval decision (for human steps)

## Configuration

### Environment Variables

- `TEMPORAL_HOST`: Temporal server host (default: `localhost`)
- `TEMPORAL_PORT`: Temporal server port (default: `7233`)
- `TEMPORAL_NAMESPACE`: Temporal namespace (default: `default`)
- `TEMPORAL_TASK_QUEUE`: Task queue name (default: `journey-executor`)
- `TEMPORAL_WORKFLOW_TIMEOUT`: Workflow timeout in seconds (default: `3600` = 1 hour)
- `TEMPORAL_ACTIVITY_TIMEOUT`: Activity timeout in seconds (default: `300` = 5 minutes)

### TemporalConfig Class

You can also configure programmatically:

```python
from temporal_executor.config import TemporalConfig

config = TemporalConfig(
    host="localhost",
    port=7233,
    namespace="default",
    task_queue="journey-executor",
    workflow_timeout=3600,
    activity_timeout=300
)
```

## Technical Implementation Details

### Activity Import Pattern

The workflow uses `workflow.unsafe.imports_passed_through()` to import activity functions:

```python
with workflow.unsafe.imports_passed_through():
    from temporal_executor.activities import (
        execute_tool_activity,
        wait_for_human_approval_activity,
        handle_step_error_activity,
    )
```

This allows workflows to reference activity functions directly in the sandboxed workflow environment.

### Activity Argument Passing

For activities with multiple parameters, arguments are passed using the `args` keyword parameter:

```python
result = await workflow.execute_activity(
    execute_tool_activity,
    args=(tool_name, params),  # Tuple of arguments
    start_to_close_timeout=timedelta(seconds=300),
    retry_policy=ACTIVITY_RETRY_POLICY
)
```

### Timeout and Retry Policy Configuration

All timeouts and retry intervals use `timedelta` objects (not floats):

```python
from datetime import timedelta
from temporalio.common import RetryPolicy

ACTIVITY_RETRY_POLICY = RetryPolicy(
    maximum_attempts=3,
    initial_interval=timedelta(seconds=1.0),  # Must be timedelta
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=60.0),  # Must be timedelta
)
```

## Limitations and Future Work

### Current Limitations

1. **Tool Execution**: Currently simulates tool execution. Real implementation needs actual tool integration
2. **Human Approvals**: Uses simulated approvals. Real implementation needs Temporal signal handling
3. **Condition Evaluation**: Simplified condition matching based on status strings. Real implementation needs expression evaluation engine
4. **Loop Conditions**: While loop conditions are not fully evaluated (simplified to check step status)
5. **ForEach Collections**: ForEach loops use placeholder collections. Real implementation needs collection retrieval from workflow state

### Future Enhancements

1. **Real Tool Integration**: Connect to actual tools (HTTP APIs, CLI commands, etc.)
2. **Signal-Based Approvals**: Implement proper Temporal signal handling for human approvals
3. **Expression Evaluation**: Add support for evaluating conditions and expressions (e.g., using a Python expression evaluator)
4. **Parallel Execution**: Support for parallel step execution where edges allow
5. **Workflow Versioning**: Handle workflow version updates and migrations
6. **Enhanced Monitoring**: Integration with Temporal UI, metrics, and observability tools
7. **Collection Management**: Proper handling of collections for forEach loops
8. **Conditional Expression Engine**: Full support for evaluating complex conditions in branching journeys

## Testing

### Manual Testing

```bash
# 1. Start Temporal server
temporal server start-dev

# 2. In one terminal, start the worker
cd temporal_executor
python run_executor.py worker

# 3. In another terminal, compile and execute a journey
# From the project root (manifest-schema-compilation/)
python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/test.json
cd temporal_executor
python run_executor.py execute ../compiled_outputs/test.json
```

### Example Usage Script

See `example_usage.py` for a complete example that:
1. Compiles a journey manifest
2. Executes it using the Temporal executor
3. Displays the results

## Integration with Compiler

The executor expects the compiled journey JSON format from the compiler:

```json
{
  "id": "journey-id",
  "name": "Journey Name",
  "version": "1.0.0",
  "type": "linear",
  "description": "Journey description",
  "entry_step_id": "step1",
  "steps_by_id": {
    "step1": {
      "id": "step1",
      "name": "Step 1",
      "kind": "task",
      "tool": "tool.name",
      "params": {}
    }
  },
  "edges": [
    {
      "source": "step1",
      "target": "step2",
      "condition": "default",
      "label": "next"
    }
  ],
  "metadata": {}
}
```

### Compiling a Journey

Before executing, you must compile a journey manifest:

```bash
# From the project root
python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/compiled.json
```

## Monitoring and Debugging

### Temporal Web UI

When using `temporal server start-dev`, access the Web UI at:
- **URL**: http://localhost:8233
- **Features**:
  - View running and completed workflows
  - Inspect workflow execution history
  - View activity execution details
  - Debug workflow failures

### Workflow Logging

The workflow includes comprehensive logging:
- Step execution start/completion
- Edge transitions
- Loop iterations
- Error conditions

Logs are visible in:
- Worker terminal output
- Temporal Web UI workflow history

## Troubleshooting

### Common Issues

1. **"Connection refused" error**:
   - Ensure Temporal server is running: `temporal server start-dev`
   - Check that the host and port match your server configuration

2. **"Activity not found" error**:
   - Ensure the worker is running and has registered the activities
   - Check that activity names match between workflow and worker

3. **"Workflow timeout" error**:
   - Increase `workflow_timeout` in `TemporalConfig`
   - Check for infinite loops or long-running steps

4. **"Step already executed" warning**:
   - This is normal for looping journeys
   - The workflow prevents infinite loops by tracking executed steps

## References

- [Temporal Documentation](https://docs.temporal.io/)
- [Temporal Python SDK](https://docs.temporal.io/dev-guide/python)
- [Temporal Workflows Guide](https://docs.temporal.io/workflows)
- [Temporal Activities Guide](https://docs.temporal.io/activities)
- [Temporal CLI Installation](https://docs.temporal.io/cli)
