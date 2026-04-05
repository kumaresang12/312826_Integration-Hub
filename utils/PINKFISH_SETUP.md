# Local LiteLLM + Pinkfish MCP Setup

This guide gets you from zero to a running local LiteLLM proxy (port 4000) with the
Pinkfish MCP tools registered and visible at `http://localhost:4000/ui/?page=mcp-servers`.

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Docker Desktop | any recent | Must be running |
| Python | 3.11+ | For the Pinkfish hub process |
| Git | any | Repo already cloned |

---

## Step 1 — Configure LiteLLM credentials

```bash
cd src/reinvention_ai_integration_hub/services/litellm_service
cp .env.example .env
```

Open `.env` and fill in **at minimum** your AWS Bedrock credentials (the default model
`sonnet-4-5` routes through Bedrock):

```dotenv
AWS_ACCESS_KEY_ID=<your key>
AWS_SECRET_ACCESS_KEY=<your secret>
AWS_REGION_NAME=us-east-1
```

All other keys (OpenAI, Anthropic, etc.) are optional unless you need those models.

---

## Step 2 — Add Pinkfish credentials to the LiteLLM `.env`

Append the following to the same `.env` file (ask the team for these values):

```dotenv
PINKFISH_API_KEY=pf_live_...
PINKFISH_ORG_ID=<numeric org id>
PINKFISH_SALESFORCE_PCID=<connection id>   # optional — only needed for Salesforce tools
PINKFISH_EXCEL_PCID=<connection id>        # optional — only needed for Excel tools
```

---

## Step 3 — Start LiteLLM

```bash
# from: src/reinvention_ai_integration_hub/services/litellm_service/
docker-compose up -d
```

Wait ~30 seconds for the health check to pass:

```bash
docker-compose ps   # STATUS should show "(healthy)"
```

Admin UI: http://localhost:4000/ui  
Login: `admin` / `admin123`  
Master key (for API calls): `sk-1234`

---

## Step 4 — Set up the Python virtual environment

```bash
# from the project root:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **One-time only.** If `.venv` already exists, just `source .venv/bin/activate`.

---

## Step 5 — Configure Pinkfish credentials for the hub process

The Pinkfish hub reads credentials from the **root `.env`** (project root, not the
litellm_service one). Copy and fill in the same Pinkfish values:

```bash
# from the project root:
cp .env.example .env
```

Add/update these fields in the root `.env`:

```dotenv
PINKFISH_API_KEY=pf_live_...
PINKFISH_ORG_ID=<numeric org id>
PINKFISH_SALESFORCE_PCID=<connection id>
PINKFISH_EXCEL_PCID=<connection id>
```

---

## Step 6 — Start the Pinkfish MCP hub

```bash
# from the project root, with .venv active:
source .venv/bin/activate
python utils/run_pinkfish_hub.py
```

Expected output:

```
INFO Loading Pinkfish tools…
INFO Pinkfish JWT refreshed
INFO Loaded 12 tools from Pinkfish 'web-search'
INFO Loaded 4 tools from Pinkfish 'web-scraping'
INFO Loaded 25 tools from Pinkfish 'pinkfish-sidekick'
INFO Loaded 34 tools from Pinkfish 'salesforce'
INFO Loaded 10 tools from Pinkfish 'microsoft-excel'
INFO Pinkfish proxy ready — 85 tools registered
INFO Started server process [...]
```

This serves the Pinkfish tool proxy at `http://localhost:8787/v2/_pinkfish_mcp/mcp`.  
**Leave this terminal open** — the hub must stay running.

---

## Step 7 — Verify tools are registered in LiteLLM

The `config.yaml` already declares the Pinkfish server, so LiteLLM registers it
automatically on startup:

```bash
curl -s http://localhost:4000/v1/mcp/server \
  -H "Authorization: Bearer sk-1234" | python3 -m json.tool
```

You should see a `pinkfish` entry with
`"url": "http://host.docker.internal:8787/v2/_pinkfish_mcp/mcp"`.

Or browse to: http://localhost:4000/ui/?page=mcp-servers

---

## Startup order (every session)

```
1. docker-compose up -d                    (LiteLLM + Postgres)
2. python utils/run_pinkfish_hub.py        (Pinkfish proxy, keep terminal open)
3. python start_server.py                  (Integration Hub API)
```

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `Pinkfish JWT refreshed` missing / auth error | Wrong `PINKFISH_API_KEY` or `PINKFISH_ORG_ID` | Check root `.env` |
| Salesforce/Excel tools missing (only 41 tools) | `PINKFISH_SALESFORCE_PCID` / `PINKFISH_EXCEL_PCID` not set | Add PCIDs to root `.env` |
| `pinkfish` not in LiteLLM MCP servers list | Hub not running on port 8787 | Start `utils/run_pinkfish_hub.py` first |
| `litellm-proxy` container unhealthy | AWS credentials missing / wrong | Check `.env` in `litellm_service/` |
| `ModuleNotFoundError: integration_hub` | Wrong working directory or venv not active | Run from project root with `.venv` active |
