# Integration Hub — Local Setup Guide

## Goal

Set up LiteLLM locally as a model proxy layer in front of the Integration Hub backend, and validate Anthropic, AWS Bedrock, and Ollama as working model providers.

## Why

The deployed backend points to a cloud LiteLLM instance. Running LiteLLM locally lets you:
- Develop and test without depending on shared cloud infra
- Swap models freely (Anthropic → Bedrock → Ollama) with a single env var change
- Understand how the model routing layer works before replicating it on the v2/Canvas extension side

## Branch

Use the `dev` branch: https://github.com/Accenture-NEU/312826_Integration-Hub/tree/dev

---

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.12+ | Use pyenv or system Python |
| Podman Desktop | Latest | [podman.io/docs/installation](https://podman.io/docs/installation) |
| PostgreSQL | 14+ | Running locally on port 5432 |
| AWS CLI | Any | Credentials configured for Bedrock access |

---

## 1. Clone & Install

```bash
git clone <repo-url>
cd 312826_Integration-Hub
python -m venv .venv
source .venv/bin/activate      # macOS/Linux
pip install -r requirements.txt
```

---

## 2. Configure Environment Files

### Root `.env`

Copy from `.env.example` and fill in:

```dotenv
# Database
DATABASE_URL=postgresql://<your-mac-username>@localhost:5432/integration_hub

# App
AUTH_METHOD=api_key
X_API_KEYS=riai-dev-key-2026-c9d5a3f7,sk-lsmVqwwtiiLerATxVUt3JQ

# LiteLLM proxy (local)
LITELLM_BASE=http://localhost:4000
LITELLM_MASTER_KEY=sk-1234
LITELLM_SSL_VERIFY=false

# Model selection — see "Switching Models" section below
INTEGRATION_HUB_UPSTREAM_MODEL=bedrock-haiku-35-xr
INTEGRATION_HUB_ROUTING_MODEL=bedrock-haiku-35-xr

# Anthropic (direct — only needed if using Anthropic models)
ANTHROPIC_API_KEY=sk-ant-api03-<your-key>

# Integration Hub server
INTEGRATION_HUB_HOST=127.0.0.1
INTEGRATION_HUB_PORT=8787
```

### `src/reinvention_ai_integration_hub/services/litellm_service/.env`

```dotenv
ANTHROPIC_API_KEY=sk-ant-api03-<your-key>

AWS_ACCESS_KEY_ID=<your-aws-access-key>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-key>
AWS_REGION_NAME=us-east-1

LITELLM_MASTER_KEY=sk-1234
UI_USERNAME=admin
UI_PASSWORD=sk-1234
```

---

## 3. Setup the Database

Kill any running backend first (it holds DB connections), then:

```bash
python db_configration/setup_database.py
```

Expected output:
```
✅ PostgreSQL connection successful
✅ Created tables: agent_registry, ih_tenant_configs, ...
✅ Loaded 1 tenant configuration(s)
✅ Loaded 8 agent(s)
```

> **Note:** The script drops and recreates the public schema on each run. If it hangs, kill any process on port 8002/8787 first: `lsof -ti :8002 :8787 | xargs kill -9`

---

## 4. Start LiteLLM + Ollama via Podman

### One-time: increase Podman VM memory

Ollama needs at least 8 GB. Default Podman VM is only 2 GB:

```bash
podman machine stop
podman machine set --memory 10240
podman machine start
```

### Start containers

```bash
cd src/reinvention_ai_integration_hub/services/litellm_service
podman compose up -d
```

This starts three containers:
- `litellm-proxy` — LiteLLM proxy on port 4000
- `litellm-postgres` — PostgreSQL for LiteLLM on port 5432 (internal)
- `litellm-ollama` — Ollama runtime on port 11434

### One-time: pull Ollama models (~5 GB total)

```bash
podman exec litellm-ollama ollama pull llama3.2      # 3B — light/fast
podman exec litellm-ollama ollama pull llama3.1:8b   # 8B — better quality
```

> The `docker-compose.yml` auto-pulls these on first start, but pulling manually lets you track progress.

---

## 5. Verify LiteLLM is Running

### Health check
```bash
curl -s http://localhost:4000/health | python3 -m json.tool
```

### Test Bedrock (recommended)
```bash
curl -s -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-1234" \
  -H "Content-Type: application/json" \
  -d '{"model":"bedrock-haiku-35-xr","messages":[{"role":"user","content":"say hi"}],"max_tokens":20}' \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['choices'][0]['message']['content'])"
```

### Test Ollama (local/free)
```bash
curl -s -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-1234" \
  -H "Content-Type: application/json" \
  -d '{"model":"ollama-llama3.2","messages":[{"role":"user","content":"say hi"}],"max_tokens":20}' \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['choices'][0]['message']['content'])"
```

### LiteLLM UI
Open [http://localhost:4000/ui](http://localhost:4000/ui) — login: `admin` / `sk-1234`

---

## 6. Start the Backend

### Port 8787 — Canvas VS Code extension (v2 API)
```bash
cd 312826_Integration-Hub
source .venv/bin/activate
python -m integration_hub
```

### Port 8002 — v1 API / curl testing
```bash
python start_server.py
```

Confirm it's up:
```bash
curl -s http://localhost:8002/health
# Expected: 401 (auth required) = server is running
```

---

## 7. Positive Flow Test (end-to-end)

```bash
curl -s -X POST http://localhost:8002/v1/chat/completions \
  -H "x-api-key: riai-dev-key-2026-c9d5a3f7" \
  -H "tenant-id: ihtenant1" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bedrock-haiku-35-xr",
    "max_tokens": 500,
    "messages": [{"role": "user", "content": "hello"}]
  }' | python3 -m json.tool
```

Expected: JSON response with `choices[0].message.content` populated and `agentic_metadata.state: "complete"`.

---

## 8. Canvas VS Code Extension

In the extension settings:
```
backendUrl: http://localhost:8787/v2
apiKey: riai-dev-key-2026-c9d5a3f7
tenantId: lhtenant1
```

---

## 9. Switching Models

Edit the root `.env` and restart `python -m integration_hub`:

```dotenv
# Bedrock Haiku — RECOMMENDED for local dev
# Fast, cheap (~$0.001/req), reliable JSON schema following
INTEGRATION_HUB_UPSTREAM_MODEL=bedrock-haiku-35-xr
INTEGRATION_HUB_ROUTING_MODEL=bedrock-haiku-35-xr

# Bedrock Sonnet — higher quality, slower, higher cost
# INTEGRATION_HUB_UPSTREAM_MODEL=bedrock-sonnet-35-xr
# INTEGRATION_HUB_ROUTING_MODEL=bedrock-sonnet-35-xr

# Anthropic direct — requires active credits on sk-ant-api03-...
# INTEGRATION_HUB_UPSTREAM_MODEL=claude-3-5-haiku
# INTEGRATION_HUB_ROUTING_MODEL=fast

# Ollama llama3.1:8b — free, local, no internet required
# Slower (~60-90s/response on CPU), less reliable JSON output
# INTEGRATION_HUB_UPSTREAM_MODEL=ollama-llama3.1
# INTEGRATION_HUB_ROUTING_MODEL=ollama-llama3.1
```

### Model Comparison

| Model | Provider | Cost | Speed | JSON Quality | Notes |
|-------|----------|------|-------|--------------|-------|
| `bedrock-haiku-35-xr` | AWS Bedrock | ~$0.001/req | Fast | ✅ Excellent | **Recommended for dev** |
| `bedrock-sonnet-35-xr` | AWS Bedrock | ~$0.003/req | Medium | ✅ Excellent | Better reasoning |
| `claude-3-5-haiku` | Anthropic | credits | Fast | ✅ Excellent | Dev account has no credits |
| `ollama-llama3.1` | Local (Ollama) | Free | ~60-90s | ⚠️ Inconsistent | Good for offline dev |
| `ollama-llama3.2` | Local (Ollama) | Free | ~30-60s | ❌ Poor | Too small for Canvas UI format |

> **Why not Anthropic direct?** The dev Anthropic account (`sk-ant-api03-...`) has low/no credits. Bedrock uses your AWS credentials — no prepaid credits needed, billed to the AWS account.

---

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| DB setup hangs at "Dropping existing tables" | Backend holds a DB connection | `lsof -ti :8002 :8787 \| xargs kill -9` then retry |
| DB setup fails with `duplicate key violates pg_type` | Leftover DB types from old schema | Fixed — script now drops entire schema |
| `400 Bad Request` on `/v1/messages` (routing) | `INTEGRATION_HUB_ROUTING_MODEL` set to `fast` (Anthropic alias, not registered in proxy) | Set to `bedrock-haiku-35-xr` or `ollama-llama3.1` |
| `500` on `/v1/agents` at startup | LiteLLM OSS doesn't support `/v1/agents` (Enterprise feature) | Safe to ignore — non-blocking |
| Ollama out of memory | Podman VM default is 2 GB | `podman machine set --memory 10240` |
| Raw JSON in Canvas extension | Small model (llama3.2 3B) poor at strict JSON | Switch to `bedrock-haiku-35-xr` or `ollama-llama3.1` |
| `No module named integration_hub.__main__` | Wrong Python / venv not activated | `source .venv/bin/activate` then retry |
