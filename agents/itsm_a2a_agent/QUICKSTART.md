# Quick Start Guide - ITSM A2A Agent

**Built with the official [A2A Python SDK](https://github.com/a2aproject/a2a-python)** for protocol compliance.

## Setup (5 minutes)

### 1. Configure Environment

```bash
cd agents/itsm_a2a_agent
cp .env.example .env
```

Edit `.env` and set:
```bash
SERVICENOW_INSTANCE_URL=https://your-instance.service-now.com
SERVICENOW_USERNAME=your-username
SERVICENOW_PASSWORD=your-password

LLM_API_URL=http://localhost:4000
LLM_API_KEY=sk-your-key
```

### 2. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt  # Includes a2a-python SDK
```

### 3. Run Agent

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8082 --reload
```

### 4. Open Test UI

```
http://localhost:8082/test
```

## Test the Agent

### Example Workflow

1. **Send Message**: `Analyze incident INC0010001`
2. **Agent Retrieves** incident from ServiceNow
3. **Agent Summarizes** with KB articles → **Approve/Reject/Request Changes**
4. **Agent Proposes** operational fix → **Approve/Reject/Request Changes**
5. **Task Completed** ✅

### Watch For:

- ✅ State timeline shows progress
- ✅ ServiceNow API logs appear in right panel
- ✅ Approval panel shows up for each gate
- ✅ Messages appear in chat interface

## Verify Installation

```bash
# Check agent health
curl http://localhost:8082/health

# Get agent card
curl http://localhost:8082/.well-known/agent.json | jq

# Send test message
curl -X POST http://localhost:8082/a2a \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "test",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "parts": [{"type": "text", "text": "Analyze incident INC0010001"}]
      }
    }
  }' | jq
```

## Docker Alternative

```bash
docker-compose up -d
docker-compose logs -f
```

## Troubleshooting

**Port 8082 in use?**
```bash
# Change AGENT_PORT in .env
AGENT_PORT=8083
```

**ServiceNow errors?**
- Verify instance URL format: `https://dev123456.service-now.com`
- Check credentials have API access
- Test: `curl -u user:pass https://instance.service-now.com/api/now/table/incident?sysparm_limit=1`

**LLM errors?**
- Ensure LiteLLM proxy is running on port 4000
- Verify API key is correct
- Test: `curl http://localhost:4000/health`

## Next Steps

1. ✅ Test with real ServiceNow incident numbers
2. ✅ Try approval workflow (Approve/Reject/Request Changes)
3. ✅ Review task persistence in `data/tasks.json`
4. ✅ Monitor API logs in test UI
5. ✅ Integration with Integration Hub (future)

## Features

- ✅ A2A Protocol compliant (using official SDK)
- ✅ Dual HITL approval gates
- ✅ ServiceNow incident + KB integration
- ✅ LLM-powered analysis (Claude Sonnet)
- ✅ JSON task persistence
- ✅ Real-time test UI
- ✅ API logs tracking
- ✅ Change request iterations

## Learn More

- **A2A SDK Integration**: See [A2A_SDK_INTEGRATION.md](A2A_SDK_INTEGRATION.md)
- **Full Documentation**: See [README.md](README.md)
- **A2A Python SDK**: https://github.com/a2aproject/a2a-python
