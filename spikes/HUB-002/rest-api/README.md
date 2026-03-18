# Journey REST API

REST API server that replicates the MCP server tools as HTTP endpoints. This is used for latency comparison between MCP protocol and direct REST calls.

## Overview

This REST API provides the same functionality as the MCP server but uses standard REST endpoints instead of the MCP protocol. The endpoints are:

- `POST /api/journey/compile` - Compile a journey definition
- `POST /api/journey/run` - Start journey execution
- `GET /api/journey/status/{runId}` - Get journey execution status

## Purpose

This API is designed for **latency comparison** with the MCP server. It uses the same:
- Schemas (Pydantic models)
- Session manager (state management)
- Business logic (journey execution)

The only difference is the transport protocol (REST vs MCP).

## Quick Start

### 1. Set Up Virtual Environment

```bash
cd rest-api

# Create virtual environment
python -m venv venv_rest

# Activate virtual environment
# On Windows:
venv_rest\Scripts\activate
# On macOS/Linux:
source venv_rest/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Start the Server

```bash
# Default port 8127 (different from MCP server's 8126)
python server.py

# Or specify port and host
python server.py --port 8127 --host 0.0.0.0
```

The server will be available at:
- API: `http://localhost:8127`
- Interactive docs: `http://localhost:8127/docs`
- OpenAPI schema: `http://localhost:8127/openapi.json`

## API Endpoints

### POST /api/journey/compile

Compile and validate a journey definition.

**Request Body:**
```json
{
  "name": "My Journey",
  "description": "A test journey",
  "steps": [
    {
      "id": "step1",
      "name": "Step 1",
      "action": "process",
      "config": {}
    }
  ]
}
```

**Response:**
```json
{
  "journeyId": "uuid",
  "status": "compiled",
  "message": "Journey 'My Journey' compiled successfully with 1 steps",
  "stepCount": 1
}
```

### POST /api/journey/run

Start journey execution. Returns immediately with a runId. Execution happens in the background.

**Request Body:**
```json
{
  "journeyId": "uuid-from-compile",
  "sessionId": "optional-session-id"
}
```

**Response:**
```json
{
  "runId": "uuid",
  "journeyId": "uuid",
  "status": "pending",
  "message": "Journey execution started",
  "sessionId": "optional-session-id"
}
```

### GET /api/journey/status/{runId}

Get the current status of a journey run.

**Response:**
```json
{
  "runId": "uuid",
  "journeyId": "uuid",
  "status": "running",
  "progress": 50.0,
  "currentStep": "step2",
  "currentStepName": "Step 2",
  "completedSteps": 1,
  "totalSteps": 2,
  "error": null,
  "startedAt": "2025-01-15T10:30:00Z",
  "completedAt": null
}
```

## Usage Examples

### Using curl

```bash
# Compile a journey
curl -X POST http://localhost:8127/api/journey/compile \
  -H "Content-Type: application/json" \
  -d @../inputs/example_journey_correct.json

# Run a journey
curl -X POST http://localhost:8127/api/journey/run \
  -H "Content-Type: application/json" \
  -d '{"journeyId": "your-journey-id"}'

# Check status
curl http://localhost:8127/api/journey/status/your-run-id
```

### Using Python (httpx)

```python
import httpx
import asyncio

async def test_rest_api():
    base_url = "http://localhost:8127"
    
    async with httpx.AsyncClient() as client:
        # Compile journey
        with open("../inputs/example_journey_correct.json") as f:
            journey_data = json.load(f)
        
        compile_response = await client.post(
            f"{base_url}/api/journey/compile",
            json=journey_data
        )
        journey_id = compile_response.json()["journeyId"]
        
        # Run journey
        run_response = await client.post(
            f"{base_url}/api/journey/run",
            json={"journeyId": journey_id}
        )
        run_id = run_response.json()["runId"]
        
        # Check status
        status_response = await client.get(
            f"{base_url}/api/journey/status/{run_id}"
        )
        print(status_response.json())

asyncio.run(test_rest_api())
```

## Latency Comparison

This REST API is designed to be compared with the MCP server for latency measurements. The test scripts in `../tests/` can be used to measure:

1. **MCP overhead**: Compare MCP tool calls vs REST API calls
2. **Protocol efficiency**: Measure the difference in request/response handling
3. **Network overhead**: Compare JSON-RPC (MCP) vs standard REST

## Differences from MCP Server

1. **Transport**: REST/HTTP instead of MCP protocol
2. **Progress Updates**: REST API doesn't support streaming progress notifications. Use polling with `/api/journey/status/{runId}` instead.
3. **Port**: Default port is 8127 (MCP server uses 8126)

## Shared Components

This REST API reuses:
- `schemas.py` - Pydantic models for validation
- `session_manager.py` - State management (journeys, runs, sessions)

This ensures identical business logic and data structures for fair comparison.

## Health Check

```bash
curl http://localhost:8127/health
```

Returns: `{"status": "healthy", "service": "journey-rest-api"}`

## API Documentation

FastAPI provides interactive API documentation:
- Swagger UI: `http://localhost:8127/docs`
- ReDoc: `http://localhost:8127/redoc`
