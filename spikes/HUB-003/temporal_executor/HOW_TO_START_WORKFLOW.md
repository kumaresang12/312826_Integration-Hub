# How to Start a Workflow

This guide explains how to start and execute journey workflows in Temporal.

## Prerequisites

1. **Temporal Server Running**: Start the Temporal development server
2. **Worker Running**: Start the Temporal worker (in a separate terminal)
3. **Compiled Journey**: Have a compiled journey JSON file ready

## Step-by-Step Instructions

### Step 1: Start Temporal Server

In **Terminal 1**, start the Temporal development server:

```bash
temporal server start-dev
```

This will:
- Start Temporal server on `localhost:7233`
- Start Web UI on `http://localhost:8233`
- Use in-memory storage (data lost on restart)

**Keep this terminal running!**

### Step 2: Start the Worker

In **Terminal 2**, start the Temporal worker:

```bash
cd temporal_executor
python run_executor.py worker
```

The worker will:
- Connect to Temporal server
- Register the `JourneyWorkflow` and all activities
- Listen for workflow tasks
- Execute workflows when they are started

**Keep this terminal running!**

### Step 3: Compile a Journey (if not already compiled)

In **Terminal 3**, compile a journey manifest:

```bash
# From the project root (manifest-schema-compilation/)

# Compile a journey manifest
python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/compiled.json

# Or compile other journey types
python -m compiler.cli compile manifests/branching_example.json --output compiled_outputs/compiled.json
python -m compiler.cli compile manifests/looping_example.json --output compiled_outputs/compiled_looping.json
python -m compiler.cli compile manifests/hitl_example.json --output compiled_outputs/compiled_hitl.json
```

### Step 4: Start the Workflow

In **Terminal 3** (or a new terminal), execute the compiled journey:

```bash
cd temporal_executor

# Execute the compiled journey
python run_executor.py execute ../compiled_outputs/compiled.json
```

Or if the compiled file is in a different location:

```bash
python run_executor.py execute compiled_outputs/compiled.json
python run_executor.py execute C:\full\path\to\compiled.json
```

## Alternative: Programmatic Approach

You can also start workflows programmatically:

```python
import asyncio
import json
from temporal_executor.client import JourneyExecutor
from temporal_executor.config import TemporalConfig

async def main():
    # Load compiled journey
    with open("compiled.json") as f:
        compiled_journey = json.load(f)
    
    # Create executor
    config = TemporalConfig(host="localhost", port=7233)
    executor = JourneyExecutor(config)
    
    try:
        # Start workflow (non-blocking)
        handle = await executor.start_workflow(compiled_journey)
        print(f"Workflow started: {handle.id}")
        
        # Wait for result (blocking)
        result = await handle.result()
        print(f"Workflow completed: {result}")
    finally:
        await executor.disconnect()

asyncio.run(main())
```

## Using the Example Script

You can also use the provided example script:

```bash
cd temporal_executor
python example_usage.py
```

This script will:
1. Compile a journey manifest automatically
2. Start the workflow
3. Wait for completion
4. Print the results

## Command-Line Options

### Execute Command Options

```bash
python run_executor.py execute <compiled_journey.json> [OPTIONS]

Options:
  --host HOST          Temporal server host (default: localhost)
  --port PORT          Temporal server port (default: 7233)
  --namespace NAME     Temporal namespace (default: default)
  --task-queue QUEUE   Task queue name (default: journey-executor)
  --workflow-id ID     Custom workflow ID (default: journey-{journey_id})
```

### Examples

```bash
# Basic execution
python run_executor.py execute compiled.json

# Custom workflow ID
python run_executor.py execute compiled.json --workflow-id my-custom-workflow-123

# Different Temporal server
python run_executor.py execute compiled.json --host 192.168.1.100 --port 7233

# Different task queue
python run_executor.py execute compiled.json --task-queue my-custom-queue
```

## Monitoring Workflow Execution

### Web UI

Open the Temporal Web UI in your browser:
```
http://localhost:8233
```

You can:
- View running workflows
- See workflow history
- Monitor activity execution
- Debug workflow issues

### Worker Logs

The worker terminal will show:
- Workflow execution logs
- Activity execution logs
- Any errors or warnings

### Client Logs

The execute command will show:
- Connection status
- Workflow start confirmation
- Final execution results

## Troubleshooting

### "Connection refused" Error

**Problem**: Cannot connect to Temporal server

**Solution**: 
- Make sure Temporal server is running (`temporal server start-dev`)
- Check the host and port are correct (default: `localhost:7233`)

### "No worker available" Error

**Problem**: Workflow starts but doesn't execute

**Solution**:
- Make sure the worker is running in a separate terminal
- Check that the task queue names match (default: `journey-executor`)
- Verify the worker successfully connected to Temporal

### "Workflow not found" Error

**Problem**: Worker can't find the workflow

**Solution**:
- Make sure `JourneyWorkflow` is imported in `client.py`
- Verify the workflow is registered in the worker: `workflows=[JourneyWorkflow]`

## Complete Example

Here's a complete example from start to finish:

```bash
# Terminal 1: Start Temporal Server
temporal server start-dev

# Terminal 2: Start Worker
cd temporal_executor
python run_executor.py worker

# Terminal 3: Compile and Execute
# From the project root (manifest-schema-compilation/)

# Compile
python -m compiler.cli compile manifests/linear_example.json --output compiled_outputs/compiled.json

# Execute
cd temporal_executor
python run_executor.py execute ../compiled_outputs/compiled.json
```

## What Happens When You Start a Workflow

1. **Client sends request** to Temporal server to start workflow
2. **Temporal server** creates workflow execution and queues tasks
3. **Worker picks up** the workflow task from the task queue
4. **Worker executes** `JourneyWorkflow.run()` method
5. **Workflow calls activities** (like `execute_tool_activity`) as needed
6. **Activities execute** in the worker process
7. **Workflow follows edges** based on activity results
8. **Workflow completes** and returns final result
9. **Client receives** the result

The workflow execution is **durable** - if the worker crashes, Temporal will resume execution from the last checkpoint.