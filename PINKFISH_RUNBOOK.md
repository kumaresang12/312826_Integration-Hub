# Pinkfish Integration Runbook

## Prerequisites

- `.venv` activated
- Podman running with LiteLLM container up on port 4000
- Project root: `/Users/sagar.rijhwani/312826_Integration-Hub`

---

## 1. Kill any existing hub process

```bash
lsof -ti:8787 | xargs kill -9
```

---

## 2. Start the hub

```bash
cd /Users/sagar.rijhwani/312826_Integration-Hub
source .venv/bin/activate
python -m integration_hub
```

**Wait for this line in the output before proceeding:**
```
Refreshed 85 proxy tool(s) from MCP Gateway
```

To run in the background (logs go to `/tmp/hub.log`):
```bash
python -m integration_hub > /tmp/hub.log 2>&1 &
sleep 30 && grep -E "Refreshed|Pinkfish|Registered MCP" /tmp/hub.log
```

---

## 3. Verify hub is healthy

```bash
curl -s http://127.0.0.1:8787/v2/health
# Expected: {"status":"ok"}
```

---

## 4. Verify both MCP endpoints (simulating LiteLLM container)

```bash
curl -s -o /dev/null -w "%{http_code}" \
  http://127.0.0.1:8787/v2/mcp/ \
  -H "Host: host.containers.internal:8787"
# Expected: 200

curl -s -o /dev/null -w "%{http_code}" \
  http://127.0.0.1:8787/v2/_pinkfish_mcp/mcp \
  -H "Host: host.containers.internal:8787"
# Expected: 200
```

---

## 5. Start LiteLLM container (if not already running)

```bash
cd /Users/sagar.rijhwani/312826_Integration-Hub/src/reinvention_ai_integration_hub/services/litellm_service
podman compose up -d
```

---

## 6. List Pinkfish tools via LiteLLM

```bash
cd /Users/sagar.rijhwani/312826_Integration-Hub/src/reinvention_ai_integration_hub/services/litellm_service/test
python test_pinkfish_mcp_flow.py --list-tools-only
```

---

## 7. Run full LLM tool-calling flow

```bash
cd /Users/sagar.rijhwani/312826_Integration-Hub/src/reinvention_ai_integration_hub/services/litellm_service/test
python test_pinkfish_mcp_flow.py --model bedrock-haiku-35-xr
```

---

## Canvas Extension Test Prompts

Once the hub is running, use these in the canvas extension:

**Web Search:**
> Search the web for the latest news on enterprise AI adoption in 2026

**Salesforce:**
> Get all open opportunities in Salesforce over $100k closing this quarter

**Multi-tool (chains web search + Salesforce):**
> Search the web for the top 5 enterprise CRM vendors, then find our existing accounts for each of them in Salesforce

---

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `[Errno 48] address already in use` | Old hub still running | `lsof -ti:8787 \| xargs kill -9` |
| `No runner registered for tool` | Hub is down | Restart hub (step 2) |
| `Refreshed 0 proxy tool(s)` | Hub MCP path wrong or hub unreachable from container | Check `host.containers.internal:8787/v2/mcp/` is reachable |
| `PINKFISH_API_KEY not set` | `.env` not loaded | Ensure `litellm_service/.env` has `PINKFISH_API_KEY` set |
