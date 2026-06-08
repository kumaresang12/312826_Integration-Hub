# Control Team Event Schemas

This folder contains the Control Team event bridge used by Integration Hub.
The JSON structures below document the emitted CT/Kafka event envelope produced by `control_team_event_emitter.py` after payload sanitization.

## Common Event Envelope

Every emitted event follows this shape:

```json
{
  "event_type": string,
  "context": {
    "schema_version": string,
    "trace_id": uuid,
    "actor_type": string,
    "status": string,
    "workflow_id": string,
    "latency_ms": int,
    "source": string,
    "jwt_token": "jwt-token"
  },
  "payload": {
    "description": string,
    "severity": string
  }
}
```

## Stream Events

### `hub.stream.started`

```json
{
  "event_type": "hub.stream.started",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "started",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Stream started",
    "severity": "info",
    "model": "bedrock-claude-sonnet-4-5",
    "timestamp": "2026-06-05T09:10:11Z"
  }
}
```

### `hub.stream.completed`

```json
{
  "event_type": "hub.stream.completed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "completed",
    "latency_ms": 146146,
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Stream ended",
    "severity": "info",
    "model": "bedrock-claude-sonnet-4-5",
    "timestamp": 1778386989.913951,
    "is_task_complete": true,
    "task_name": "conversation",
    "task_response": "LLM",    
    "total_characters": 21594,
    "total_chunks": 238
  }
}
```

### `hub.stream.failed`

This variant is emitted when a stream completes with `is_task_complete=false` or equivalent failed flag.

```json
{
  "event_type": "hub.stream.failed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "40b860dd-e630-4bf5-baf6-14ef9066dae2",
    "actor_type": "system",
    "workflow_id": "exec-ihtenant1-j-1A0..",
    "status": "failed",
    "latency_ms": 1835938,
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Stream failed",
    "severity": "error",
    "model": "bedrock-claude-sonnet-4-5",
    "error": "",
    "timestamp": "2026-06-05T09:12:00.123456Z"
  }
}
```

## Journey Events

### `hub.journey.execution.started`

```json
{
  "event_type": "hub.journey.execution.started",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "started",
    "workflow_id": "exec-ihtenant1-j-1A0..",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Journey execution started",
    "severity": "info",
    "total_steps": 6,
    "event_message": "Starting execution of 6 steps (max 1 concurrent)",
    "timestamp": "2026-06-05T09:20:00Z"
  }
}
```

### `hub.journey.execution.completed`

```json
{
  "event_type": "hub.journey.execution.completed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "completed",
    "workflow_id": "exec-ihtenant1-j-100",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Journey execution completed",
    "severity": "info",
    "steps_completed": 6,
    "steps_failed": 0,
    "steps_skipped": 0,
    "total_steps": 6,
    "event_message": "Execution completed successfully",
    "timestamp": "2026-06-05T09:21:10Z"
  }
}
```

### `hub.journey.execution.failed`

This variant is emitted when `journey_run_completed` arrives with `status=failed`.

```json
{
  "event_type": "hub.journey.execution.failed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "workflow_id": "exec-ihtenant1-j-1B0..",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Journey execution failed",
    "severity": "error",
    "journey_id": "j-1B0..",
    "steps_completed": 3,
    "steps_failed": 1,
    "steps_skipped": 2,
    "total_steps": 6,
    "error": ""
  }
}
```

## Step Events

### `hub.step.execution.started`

```json
{
  "event_type": "hub.step.execution.started",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "agent",
    "status": "started",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Step execution started",
    "severity": "info",
    "eventMessage": "Step 1: started",
    "step_id": "step-1",
    "step_number": 1,
    "agent_used": "analyst-003",
    "step_name": "Food Delivery Market Research",
    "agent_id": "analyst-003",
    "matched_agent_name": "Value Analyst",
    "mcp_tool_name": "tavily_search" | None,
    "tool_chain": ["tavily_search"] | None,
    "timestamp": 1778757571.663496
  }
}
```

### `hub.step.execution.completed`

```json
{
  "event_type": "hub.step.execution.completed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "status": "completed",
    "latency_ms": 2436,
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Step execution completed",
    "severity": "info",
    "eventMessage": "Step completed",
    "step_number": 1,
    "step_name": "Food Delivery Market Research",
    "step_description": "Survey tier 2 and tier 3 cities",
    "agent_id": "analyst-003",
    "output_length": 1240,
    "error": None,
    "timestamp": 1778757573.6804974,
    "mcp_tool_name": "tavily_search",
    "tool_chain": ["tavily_search"],
    "model": "direct-api:http://ih-agents-alb-1654114122.us-east-1.elb.amazonaws.com/riai/agent/scrum-master"
  }
}
```

### `hub.step.execution.failed`

```json
{
  "event_type": "hub.step.execution.failed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "agent",
    "status": "failed",
    "duration_ms": 60000,
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Step execution failed",
    "severity": "error",
    "step_id": "step-4",
    "step_number": 4,
    "step_name": "Price Benchmark",
    "agent_id": "analyst-007",
    "error": "'503 Server Error: Service Temporarily Unavailable for url: http://ih-agen..."
  }
}
```

### `hub.step.execution.retry`

```json
{
  "event_type": "hub.step.execution.retry",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "agent",
    "status": "in_progress",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Step retry started",
    "severity": "warning",
    "step_id": "Step: 1",
    "step_name": "Price Benchmark",
    "agent_id": "analyst-007",
    "retry_attempt": 2,
    "retry_reason": "HTTPConnectionPool error",
    "timestamp": 1778757601.121
  }
}
```

## Error Events

All HTTP-derived CT error events share the same payload shape. The `event_type` is selected from the HTTP status code.

### `hub.auth.failed`

```json
{
  "event_type": "hub.auth.failed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Authentication failed",
    "severity": "error",
    "error": "ValueError",
    "error_message": "Access token has expired",
    "http_status": 401,
    "endpoint": "'/v1/chat/completions/stream",
    "method": "POST"
  }
}
```

### `hub.access.denied`

```json
{
  "event_type": "hub.access.denied",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Access denied",
    "severity": "error",
    "error": "AccessDenied",
    "error_message": "Insufficient role",
    "http_status": 403,
    "endpoint": "'/v1/chat/completions/stream",
    "method": "POST"
  }
}
```

### `hub.validation.failed`

```json
{
  "event_type": "hub.validation.failed",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Validation failed",
    "severity": "error",
    "error": "",
    "error_message": "",
    "http_status": 400,
    "endpoint": "/v1/chat/completions/stream",
    "method": "POST"
  }
}
```

### `hub.resource.not_found`

```json
{
  "event_type": "hub.resource.not_found",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Resource not found",
    "severity": "error",
    "error": "HTTPException",
    "error_message": "Journey not found: j-4add2d75fdb7",
    "http_status": 404,
    "endpoint": "/v1/journeys/j-4add..",
    "method": "GET"
  }
}
```

### `hub.state.conflict`

```json
{
  "event_type": "hub.state.conflict",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "State conflict",
    "severity": "error",
    "error": "",
    "error_message": "",
    "http_status": 409,
    "endpoint": "",
    "method": "POST"
  }
}
```

### `hub.dependency.unavailable`

```json
{
  "event_type": "hub.dependency.unavailable",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Dependency unavailable",
    "severity": "error",
    "error": "HTTPException",
    "error_message": "Execution service not initialised. Temporal may be unavailable.",
    "http_status": 503,
    "endpoint": "/v1/journeys",
    "method": "POST"
  }
}
```

### `hub.timeout`

```json
{
  "event_type": "hub.timeout",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "4a031aab-9ec9-45d2-a3d4-3d808da61d33",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Operation timed out",
    "severity": "error",
    "error": "",
    "error_message": "",
    "http_status": 408,
    "endpoint": "",
    "method": "POST"
  }
}
```

### `hub.internal.error`

```json
{
  "event_type": "hub.internal.error",
  "context": {
    "schema_version": "v1.0.0",
    "trace_id": "trace-http-500",
    "actor_type": "system",
    "status": "failed",
    "source": "integration-hub",
    "jwt_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "payload": {
    "description": "Internal error",
    "severity": "error",
    "error": "RuntimeError",
    "error_message": "Caught handled exception, but response already started.",
    "http_status": 500,
    "endpoint": "/v1/chat/completions/stream",
    "method": "POST"
  }
}
```

## Mapping Summary

Incoming lifecycle events are mapped to emitted CT event types as follows:

| Source event | Source status | Emitted `event_type` |
| --- | --- | --- |
| `stream_lifecycle` | `started` | `hub.stream.started` |
| `stream_lifecycle` | `completed` | `hub.stream.completed` |
| `stream_lifecycle` | `completed` with failed completion flag | `hub.stream.failed` |
| `journey_lifecycle` | `journey_run_started` | `hub.journey.execution.started` |
| `journey_lifecycle` | `journey_run_completed` | `hub.journey.execution.completed` |
| `journey_lifecycle` | `journey_run_completed` with `status=failed` | `hub.journey.execution.failed` |
| `step_lifecycle` | `started` | `hub.step.execution.started` |
| `step_lifecycle` | `completed` | `hub.step.execution.completed` |
| `step_lifecycle` | `failed` | `hub.step.execution.failed` |
| `step_lifecycle` | `retry` | `hub.step.execution.retry` |
| `auth_lifecycle` | `failed` | `hub.auth.failed` |
| `access_lifecycle` | `denied` | `hub.access.denied` |
| `validation_lifecycle` | `failed` | `hub.validation.failed` |
| `resource_lifecycle` | `not_found` | `hub.resource.not_found` |
| `state_lifecycle` | `conflict` | `hub.state.conflict` |
| `dependency_lifecycle` | `unavailable` | `hub.dependency.unavailable` |
| `timeout_lifecycle` | `failed` | `hub.timeout` |
| `internal_lifecycle` | `failed` | `hub.internal.error` |

