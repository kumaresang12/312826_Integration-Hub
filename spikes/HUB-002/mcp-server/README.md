# Journey MCP Server

Minimal MCP server implementing `journey.compile`, `journey.run`, and `journey.status` tools with real-time progress notifications via FastMCP Context.

## Overview

This server provides a simple interface for compiling, running, and monitoring journey executions. It demonstrates:
- MCP tool implementation using FastMCP
- Real-time progress streaming via `ctx.report_progress()` (MCP progress protocol)
- Session management across multiple requests
- FastMCP Context integration for logging and progress reporting

## Project Structure

```
journey-mcp-server/
├── server.py              # Main MCP server with journey.* tools
├── schemas.py             # Pydantic models for requests/responses
├── session_manager.py     # Session and journey state management
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Project configuration
└── README.md              # This file
```

## Installation

1. Install dependencies:
```bash
cd journey-mcp-server
pip install -r requirements.txt
```

## Running the Server

### Standalone
```bash
cd journey-mcp-server
python server.py
```

The server will start on `http://0.0.0.0:8126/mcp` by default.

### Custom Port/Host
```bash
python server.py --port 9000 --host 127.0.0.1
```

## Tools

### journey.compile

Compiles and validates a journey definition.

**Input:**
```json
{
  "journey": {
    "name": "My Journey",
    "description": "A sample journey",
    "steps": [
      {
        "id": "step1",
        "name": "Step 1: Initialize",
        "action": "initialize",
        "config": {"delay": 1.0}
      },
      {
        "id": "step2",
        "name": "Step 2: Process",
        "action": "process"
      }
    ]
  }
}
```

**Output:**
```json
{
  "journeyId": "uuid",
  "status": "compiled",
  "message": "Journey 'My Journey' compiled successfully with 2 steps",
  "stepCount": 2
}
```

### journey.run

Executes a compiled journey and streams progress updates via MCP progress notifications.

**Input:**
```json
{
  "journeyId": "uuid-from-compile",
  "sessionId": "optional-session-id"
}
```

**Output:**
```json
{
  "runId": "uuid",
  "journeyId": "uuid",
  "status": "completed",
  "message": "Journey execution completed",
  "sessionId": "optional-session-id"
}
```

**Progress Notifications:**
During execution, the server sends progress updates via `ctx.report_progress()`:
- Progress percentage (0-100)
- Current step information
- Status messages

Clients receive these notifications through the MCP progress protocol when using FastMCPClient with a `progress_handler`.

### journey.status

Gets the current status of a journey run.

**Input:**
```json
{
  "runId": "uuid-from-run"
}
```

**Output:**
```json
{
  "runId": "uuid",
  "journeyId": "uuid",
  "status": "running",
  "progress": 50.0,
  "currentStep": "step2",
  "currentStepName": "Step 2: Process",
  "completedSteps": 1,
  "totalSteps": 2,
  "error": null,
  "startedAt": "2025-01-15T10:30:00Z",
  "completedAt": null
}
```

**Status Values:**
- `pending`: Run created but not started
- `running`: Currently executing
- `completed`: All steps finished successfully
- `failed`: Execution failed (check `error` field)

## Progress Streaming

Progress updates are sent in real-time using FastMCP's Context API:

1. **MCP Progress Protocol**: The server uses `ctx.report_progress(progress, total, message)` to send progress notifications
2. **Client Reception**: Clients using `FastMCPClient` with a `progress_handler` receive these notifications automatically
3. **Real-time Updates**: Progress percentage (0-100) and current step information are updated as the journey executes

The server emits progress notifications at:
- Journey start (0%)
- Before each step execution
- After each step completion
- Journey completion (100%)
- On errors

## Session Management

Sessions allow tracking multiple runs together:

```python
# Create multiple runs in the same session
session_id = "my-session-123"

# Run 1
run1 = journey.run(journeyId=journey_id, sessionId=session_id)

# Run 2
run2 = journey.run(journeyId=journey_id, sessionId=session_id)

# All runs are tracked under the same session
```

Session data persists across multiple requests, enabling:
- Tracking related executions
- Grouping runs for analysis
- Maintaining context across tool calls

## Example Usage

### Using Canvas Client

The recommended way to use this server is with the Canvas client:

```bash
# Start the server
python journey-mcp-server/server.py

# In another terminal, run a journey
python canvas/canvas.py example_journey_correct.json
```

The Canvas client automatically:
- Connects to the server
- Compiles the journey
- Executes it with real-time progress updates
- Displays progress notifications

### Python Client Example

```python
from fastmcp import Client as FastMCPClient

async def run_journey():
    async def on_progress(progress, total, message):
        print(f"Progress: {progress}/{total} - {message}")
    
    async with FastMCPClient("http://localhost:8126/mcp", progress_handler=on_progress) as client:
        # Compile journey
        compile_result = await client.call_tool("journey.compile", {
            "journey": {
                "name": "Test Journey",
                "steps": [
                    {"id": "step1", "name": "Step 1", "action": "test"}
                ]
            }
        })
        journey_id = compile_result.data["journeyId"]
        
        # Run journey (progress notifications received via on_progress)
        run_result = await client.call_tool("journey.run", {
            "journeyId": journey_id
        })
        run_id = run_result.data["runId"]
        
        # Get final status
        status_result = await client.call_tool("journey.status", {
            "runId": run_id
        })
        print(f"Final status: {status_result.data}")

asyncio.run(run_journey())
```

## Architecture

### Components

1. **Server (`server.py`)**: FastMCP server with three journey tools
2. **Schemas (`schemas.py`)**: Pydantic models for validation
3. **Session Manager (`session_manager.py`)**: Thread-safe state management

### Progress Reporting

- **FastMCP Context**: Uses `ctx.report_progress()` for progress notifications
- **MCP Protocol**: Progress sent via MCP progress protocol notifications
- **Client Integration**: Clients receive notifications via `progress_handler` callback
- **Real-time Updates**: Progress updated during step execution

### State Management

- **In-Memory Storage**: All state stored in memory (no persistence)
- **Thread-Safe**: Uses RLock for concurrent access
- **Session Tracking**: Maps sessionId → list of runIds
- **Run Tracking**: Maps runId → run status and progress

### Execution Model

- **Async Execution**: Journey execution runs asynchronously
- **Progress Streaming**: Real-time progress via `ctx.report_progress()`
- **Configurable Delays**: Step execution delays configurable per step
- **Error Handling**: Failures reported via progress notifications and final response

## Limitations

- **No Persistence**: State is lost on server restart
- **In-Memory Only**: Not suitable for production scale
- **Simulated Execution**: Steps are simulated with delays (not real actions)
- **No Authentication**: No security/authentication implemented

## Future Enhancements

- Add persistence (database/file storage)
- Implement real step execution (not just simulation)
- Add authentication and authorization
- Support for journey cancellation
- Journey templates and versioning
