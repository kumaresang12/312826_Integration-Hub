# ITSM A2A Agent - Standalone ServiceNow Incident Resolution Agent

A standalone A2A (Agent-to-Agent) protocol-compliant agent for analyzing and resolving ServiceNow incidents with human-in-the-loop workflow, operational fix proposals, and Knowledge Base integration.

**Built with the official [A2A Python SDK](https://github.com/a2aproject/a2a-python)** for full protocol compliance.

## Features

- ✅ **A2A Protocol Compliant** - Built with official A2A Python SDK (Google A2A v1.0)
- 🔄 **Human-in-the-Loop (HITL)** - Dual approval gates with change request iteration
- 📋 **ServiceNow Integration** - Incident retrieval, KB article search, similar incident analysis
- 🤖 **LLM-Powered Analysis** - Claude Sonnet via LiteLLM for incident summarization and resolution proposals
- 💾 **Task Persistence** - JSON-based task storage with state history and API logs
- 🎨 **Test UI** - Real-time chat interface with state timeline and API logs
- 🔧 **Operational Fixes** - Focus on restart, config, cache, scale, and log analysis strategies
- 📦 **SDK-Driven** - Uses A2A SDK models for AgentCard, Task, Messages, and Artifacts

## Architecture

### A2A SDK Integration

This agent leverages the official [a2a-python](https://github.com/a2aproject/a2a-python) SDK for:
- **Agent Card** - `AgentCard`, `AgentSkill`, `AgentCapabilities` models
- **Messages** - `SendMessageRequest`, `SendMessageResponse` with proper serialization
- **Tasks** - `Task`, `TaskStatus`, `TaskState` for lifecycle management
- **Artifacts** - `Artifact`, `ArtifactPart` for structured outputs
- **Protocol** - JSON-RPC 2.0 validation and error handling

### Workflow Steps

1. **Incident Retrieval** - Extract incident number and fetch from ServiceNow
2. **Incident Summarization** (HITL Gate 1) - Analyze with KB articles, await approval
3. **Resolution Proposal** (HITL Gate 2) - Generate operational fix plan, await approval
4. **Completion** - Task completed with approved resolution

### HITL Approval Options

- ✓ **Approve** - Proceed to next step
- ✗ **Reject** - Cancel task
- ↻ **Request Changes** - Provide feedback and retry with improvements (unlimited iterations)

## Quick Start

### Prerequisites

- Python 3.11+
- ServiceNow instance with API access
- LiteLLM proxy server running (for Claude Sonnet)
- A2A Python SDK (automatically installed via requirements.txt)

### Installation

```bash
# 1. Navigate to agent directory
cd agents/itsm_a2a_agent

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your ServiceNow and LiteLLM credentials

# 5. Run agent
uvicorn app.main:app --host 0.0.0.0 --port 8082 --reload
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop agent
docker-compose down
```

## Configuration

Edit `.env` file with your credentials:

### Required Settings

```bash
# ServiceNow (REQUIRED)
SERVICENOW_INSTANCE_URL=https://dev123456.service-now.com
SERVICENOW_USERNAME=admin
SERVICENOW_PASSWORD=your-password

# LiteLLM (REQUIRED)
LLM_API_URL=http://localhost:4000
LLM_API_KEY=sk-your-api-key
LLM_MODEL=bedrock-claude-sonnet-4-5
```

### Optional Settings

```bash
# GitHub (for future code analysis features)
GITHUB_TOKEN=ghp_your_token

# HITL Timeouts (seconds)
HITL_SUMMARY_TIMEOUT=300
HITL_RESOLUTION_TIMEOUT=300
HITL_INCIDENT_NOT_FOUND_TIMEOUT=60

# Task Storage
TASK_STORAGE_PATH=./data/tasks.json
```

## Usage

### Test UI

Open your browser to:
```
http://localhost:8082/test
```

Features:
- Chat interface for A2A messages
- Visual state timeline
- Approval panel with 3-button workflow
- ServiceNow API logs with timing
- Real-time task updates (2s polling)

### Example Messages

```
Analyze incident INC0010001
Fix incident INC0012345
Retrieve incident INC0099999
```

### API Endpoints

#### A2A Protocol

**Agent Card Discovery**
```bash
curl http://localhost:8082/.well-known/agent.json | jq
```

**Send Message (JSON-RPC 2.0)**
```bash
curl -X POST http://localhost:8082/a2a \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "test-001",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "parts": [{"type": "text", "text": "Analyze incident INC0010001"}]
      }
    }
  }' | jq
```

#### HITL Approval

```bash
curl -X POST http://localhost:8082/hitl/approve \
  -H "Content-Type: application/json" \
  -d '{
    "taskId": "task-uuid",
    "decision": "approved",
    "decidedBy": "user@example.com"
  }' | jq
```

#### Task Management

**Get Task Details**
```bash
curl http://localhost:8082/tasks/{taskId} | jq
```

**Get API Logs**
```bash
curl http://localhost:8082/api/logs/{taskId} | jq
```

**List All Tasks**
```bash
curl http://localhost:8082/tasks | jq
```

**Health Check**
```bash
curl http://localhost:8082/health | jq
```

## Project Structure

```
itsm_a2a_agent/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application with A2A SDK
│   ├── config.py               # Settings management
│   ├── agent_card.py           # A2A agent card using SDK
│   ├── clients/
│   │   ├── servicenow_client.py # ServiceNow API client
│   │   └── llm_client.py        # LiteLLM proxy client
│   ├── handlers/
│   │   ├── incident_retriever.py     # Step 1: Retrieve incident
│   │   ├── incident_summarizer.py    # Step 2: Summarize + HITL Gate 1
│   │   ├── resolution_proposer.py    # Step 3: Propose fix + HITL Gate 2
│   │   └── hitl_manager.py           # HITL workflow manager
│   ├── models/
│   │   ├── task.py             # Task models (SDK-compatible)
│   │   ├── hitl.py             # HITL models
│   │   ├── servicenow.py       # ServiceNow data models
│   │   └── responses.py        # A2A response models
│   └── storage/
│       └── task_store.py       # JSON task persistence
├── test_ui/
│   ├── index.html              # Test UI interface
│   ├── style.css               # UI styles
│   └── app.js                  # UI JavaScript
├── data/
│   └── tasks.json              # Persistent task storage
├── requirements.txt            # Python dependencies (includes a2a-python)
├── Dockerfile                  # Docker image
├── docker-compose.yml          # Docker Compose config
├── .env.example                # Environment template
└── README.md                   # This file
```

## Task State Flow

```
SUBMITTED → WORKING → INPUT_REQUIRED (HITL Gate 1: Summary)
    ↓           ↑____________|
WORKING → INPUT_REQUIRED (HITL Gate 2: Resolution)
    ↓           ↑____________|
COMPLETED
```

**State Descriptions:**
- `SUBMITTED` - Task created, queued for processing
- `WORKING` - Agent actively processing
- `INPUT_REQUIRED` - Awaiting human approval/input
- `COMPLETED` - Task finished successfully
- `FAILED` - Error occurred or rejected
- `CANCELLED` - User cancelled task

## ServiceNow API Integration

The agent uses ServiceNow Table API with Basic Authentication:

**Endpoints Used:**
- `GET /api/now/table/incident` - Fetch incident details
- `GET /api/now/table/kb_knowledge` - Search KB articles (top 3)
- `GET /api/now/table/incident?state=6` - Find similar resolved incidents

**API Logs:**
- Per-task ring buffer (max 100 entries)
- Includes: method, endpoint, status code, duration, errors
- Available via `/api/logs/{taskId}` endpoint

## LLM Integration

Uses LiteLLM proxy for Claude Sonnet via AWS Bedrock:

**Endpoints:**
- `POST /v1/chat/completions` - OpenAI-compatible completion API

**Prompts:**
1. **Incident Summarization** - Analyze priority, symptoms, impact with KB context
2. **Resolution Proposal** - Propose operational fix (restart/config/cache/scale/logs)

**Temperature:** 0.0 for consistent outputs
**Max Tokens:** 4096

## HITL Workflow

### Approval Gates

**Gate 1: Incident Summary**
- Reviews incident details + KB articles
- Options: Approve → Gate 2 | Reject → FAILED | Request Changes → Retry with feedback

**Gate 2: Resolution Proposal**
- Reviews operational fix plan + similar incidents
- Options: Approve → COMPLETED | Reject → FAILED | Request Changes → Retry with feedback

### Change Request Iterations

- Unlimited iterations supported
- Each iteration includes previous feedback
- LLM regenerates output addressing user comments
- Iteration count tracked in task state

### Timeouts

- Summary approval: 300s (5 minutes)
- Resolution approval: 300s (5 minutes)
- Incident not found: 60s (1 minute)

## Troubleshooting

### Agent Won't Start

```bash
# Check if port 8082 is available
lsof -i :8082

# Verify environment variables
cat .env

# Check logs
uvicorn app.main:app --host 0.0.0.0 --port 8082 --log-level debug
```

### ServiceNow Connection Fails

```bash
# Test ServiceNow credentials
curl -u username:password https://your-instance.service-now.com/api/now/table/incident?sysparm_limit=1

# Check SERVICENOW_INSTANCE_URL format (must include https://)
echo $SERVICENOW_INSTANCE_URL
```

### LLM Requests Failing

```bash
# Verify LiteLLM proxy is running
curl http://localhost:4000/health

# Test API key
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer $LLM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"bedrock-claude-sonnet-4-5","messages":[{"role":"user","content":"test"}]}'
```

### Tasks Not Persisting

```bash
# Check data directory exists and is writable
ls -la data/

# Verify TASK_STORAGE_PATH setting
echo $TASK_STORAGE_PATH

# Check for JSON syntax errors
cat data/tasks.json | jq
```

## Development

### Running in Development Mode

```bash
# With auto-reload
uvicorn app.main:app --host 0.0.0.0 --port 8082 --reload

# With debug logging
uvicorn app.main:app --host 0.0.0.0 --port 8082 --log-level debug
```

### Testing A2A Compliance

```bash
# Verify agent card
curl http://localhost:8082/.well-known/agent.json | jq '.capabilities.humanInTheLoop'

# Test message flow
# 1. Send initial message
# 2. Check state transitions
# 3. Test approval workflow
# 4. Verify task persistence
```

### Adding New Features

The agent is designed for easy extension:

1. **New Handlers** - Add to `app/handlers/`
2. **New ServiceNow APIs** - Extend `servicenow_client.py`
3. **New LLM Prompts** - Update `llm_client.py` methods
4. **New HITL Steps** - Add to `HITLStep` enum and `hitl_manager.py`

## Integration with Integration Hub

This agent is designed to run standalone but can be integrated with Integration Hub:

1. Register agent in Integration Hub's `agent_registry`
2. Set `agent_type: "a2a"` and `protocol: "a2a"`
3. Integration Hub will discover agent via `/.well-known/agent.json`
4. Hub will call agent via `/a2a` endpoint for step execution

**Agent Registry Entry:**
```json
{
  "agent_id": "itsm-a2a-001",
  "agent_type": "a2a",
  "url": "http://itsm-agent-service:8082",
  "runtime": {
    "protocol": "a2a",
    "http_config": {
      "base_url": "http://itsm-agent-service:8082",
      "endpoints": {"execute": {"path": "/a2a"}}
    }
  }
}
```

## License

Part of the Integration Hub project.

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f`
2. Verify configuration: `.env` file settings
3. Test connectivity: ServiceNow and LiteLLM endpoints
4. Review task state: `/tasks/{taskId}` endpoint
