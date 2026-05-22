# HUB-007 LiteLLM + OpenRouter Setup

## Prerequisites

- Docker and Docker Compose installed
- LiteLLM stack running from this folder

Start services:

```bash
docker compose up -d --build
```

LiteLLM endpoints:

- Proxy API: `http://localhost:4000`
- Admin UI: `http://localhost:4000/ui`

---

## Step 1: Generate OpenRouter API Key

1. Open OpenRouter Dashboard.
2. Create a new API key.
3. Copy the generated key.

Example:

```text
sk-or-v1-xxxxxxxxxxxxxxxx
```

---

## Step 2: Add Model in LiteLLM UI

Navigate to:

LiteLLM Admin UI -> Models -> Add Model

Fill the following details:

| Field | Value |
|---|---|
| Provider | openrouter |
| Public Model Name | openrouter/openai/gpt-oss-20b |
| LiteLLM Model Name | openrouter/openai/gpt-oss-20b |
| API Key | <OPENROUTER_API_KEY> |

---

## Step 3: Save and Test Connection

1. Click **Save**.
2. Click **Test Connection**.
3. Verify successful response.

---

## Test with curl

### 1) Verify model is visible in LiteLLM

```bash
curl -s http://localhost:4000/v1/models \
  -H "Authorization: Bearer <litellm_master_key>"
```

You should see `openrouter/openai/gpt-oss-20b` in the models list.

### 2) Run a chat completion through LiteLLM

```bash
curl -s http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <litellm_master_key>" \
  -d '{
    "model": "openrouter/auto",
    "messages": [
      {"role": "user", "content": "Say hello from OpenRouter via LiteLLM"}
    ]
  }'
```

---

## Comparison: OpenRouter Auto Mode vs LiteLLM Auto Mode

| Topic | OpenRouter Auto Mode (`openrouter/auto`) | LiteLLM Auto Mode (`auto`) |
|---|---|---|
| Where routing happens | OpenRouter platform | LiteLLM proxy layer |
| Model selection control | OpenRouter decides best available model | LiteLLM decides from configured providers/models |
| Vendor flexibility | Primarily OpenRouter ecosystem | Multi-provider abstraction (OpenAI, OpenRouter, Azure, etc.) |
| Best use case | Quick start with minimal routing setup | Centralized enterprise routing and policy control |
| Cost/latency optimization | Managed by OpenRouter | Can be managed via LiteLLM routing + provider config |
| Governance and standardization | Depends on OpenRouter account setup | Stronger central governance through one proxy endpoint |
| Fallback behavior | OpenRouter internal fallback rules | LiteLLM fallback/retry strategy (if configured) |
| API surface used by app | OpenRouter-compatible route via LiteLLM model name | Same LiteLLM API surface with `model: "auto"` |

### When to use which

- Use **OpenRouter Auto Mode** when you want OpenRouter to choose the best model with minimal setup.
- Use **LiteLLM Auto Mode** when you want one centralized gateway and consistent routing/policy across multiple providers.

---

## LiteLLM Auto Mode: Two Approaches

LiteLLM Auto Mode can be implemented in two ways:

1. Semantic Auto Routing
2. Complexity Router (rule-based)

### Semantic Auto Router vs Complexity Router

| Feature | Semantic Auto Router | Complexity Router |
|---|---|---|
| Classification | Embedding-based matching | Rule-based scoring |
| Latency | ~100-500ms (embedding API) | <1ms |
| API Calls | Requires embedding model | None |
| Training | Requires utterance examples | Works out of the box |
| Best For | Intent-based routing | Cost optimization |

### When to use Complexity Router

Use Complexity Router when you want to:

- Route simple queries to cheaper or faster models (for example, `gpt-4o-mini`).
- Route complex queries to more capable models (for example, `claude-sonnet-4`).
- Minimize routing overhead latency.
- Avoid additional embedding API cost.

---

## OpenRouter Auto Mode: How It Works

1. Prompt Analysis: Your prompt is analyzed by NotDiamond routing.
2. Model Selection: The system selects an optimal model for the task.
3. Request Forwarding: The request is forwarded to the selected model.
4. Response Tracking: Response metadata indicates which model was used.
