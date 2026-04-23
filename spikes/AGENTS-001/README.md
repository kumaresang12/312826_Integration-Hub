# Multi-Agent AI System

A multi-persona AI assistant built with **FastAPI**, **LangGraph**, and **AWS Bedrock (Claude)**. The system provides 7 specialized agent personas — each offering a distinct professional perspective on the same query — with support for file uploads, multiple output formats, and side-by-side comparison.

---

## Architecture

```
┌─────────────────────────────────────────────┐
│  Frontend  (ui/frontend_agents.html)        │
│  Single-page app with agent selector,       │
│  file upload, query bar, comparison view    │
└──────────────────┬──────────────────────────┘
                   │  HTTP (JSON / multipart)
┌──────────────────▼──────────────────────────┐
│  FastAPI Backend  (app.py)                  │
│  REST API with CORS, file parsing,          │
│  advanced options, health checks            │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  LangGraph Agent Engine  (agent.py)         │
│  State-machine workflow, persona loader,    │
│  system prompt builder, output formatter    │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  AWS Bedrock  (Claude LLM)                  │
│  Text generation via langchain-aws          │
└─────────────────────────────────────────────┘
```

### Key Files

| File | Purpose |
|---|---|
| `app.py` | FastAPI REST API — routes, file parsers, response formatting |
| `agent.py` | LangGraph agent — persona management, prompt assembly, LLM invocation |
| `config.py` | Environment-variable-based configuration with validation |
| `skills/agents/*.md` | Markdown persona definitions loaded at startup |
| `ui/frontend_agents.html` | Self-contained frontend SPA |
| `Dockerfile` | Python 3.11 slim container image |
| `docker-compose.yml` | Single-service orchestration with health checks |

---

## Agent Personas

Each persona is a Markdown file in `skills/agents/` that defines the agent's role, competencies, behavior, and output styling. They are auto-discovered at startup.

| Persona | File | Focus |
|---|---|---|
| **Solutions Architect** | `architect.md` | System design, microservices, cloud architecture, ADRs |
| **Business Analyst** | `business_analyst.md` | Market research, BRD, SWOT, stakeholder analysis |
| **Developer** | `developer.md` | Code implementation, debugging, design patterns, TDD |
| **Scrum Master** | `scrum_master.md` | User stories, sprint planning, retrospectives, velocity |
| **QA Engineer** | `tester.md` | Test strategy, test cases, defect analysis, automation |
| **UI Developer** | `ui_developer.md` | Data visualization, HTML tables, metric cards |
| **UX Designer** | `ux_expert.md` | Wireframes, design systems, accessibility (WCAG 2.1 AA) |

To add a new persona, create a new `.md` file in `skills/agents/`. It will be picked up automatically on the next restart.

---

## How It Works

1. **Startup** — `app.py` initializes the `Agent` class, which scans `skills/agents/` and caches every `.md` file as a named persona.
2. **Request** — The frontend (or any HTTP client) sends a `POST /api/query` with the query text, optional file attachments, desired agent type, and output format.
3. **File Parsing** — Uploaded files (`.txt`, `.md`, `.xlsx`, `.docx`, `.pdf`) are parsed into plain text and injected into the prompt as context.
4. **Prompt Assembly** — `agent.py` builds a system prompt by combining the selected persona, file context, output-format instructions, and any advanced options (deliverable, methodology, industry, etc.).
5. **LangGraph Workflow** — A single-node LangGraph state graph invokes AWS Bedrock with the assembled prompt and user query.
6. **Response** — The LLM output is cleaned (HTML extraction / markdown stripping) and returned as JSON with both `html_content` and `md_content` fields.
7. **Rendering** — The frontend renders the response in HTML or monospace markdown, with tabs for single-agent and compare-all views.

---

## Prerequisites

- **Python 3.11+**
- **AWS Account** with Bedrock access and Claude model enabled
- AWS credentials (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)

---

## Setup

### 1. Clone and install

```bash
git clone <repo-url>
cd Agent
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

Create a `.env` file in the project root:

```env
# Required — AWS credentials
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_REGION=us-east-1

# Model (defaults shown)
MODEL_ID=us.anthropic.claude-sonnet-4-5-20250929-v1:0
MAX_TOKENS=8192
TEMPERATURE=0.7

# Optional — default agent persona (leave blank for no default)
AGENT_TYPE=

# Output format: md | html | both
OUTPUT_FORMAT=md

# Timeouts (seconds) — read timeout covers the full LLM generation time
BEDROCK_READ_TIMEOUT=600
BEDROCK_CONNECT_TIMEOUT=10
UVICORN_TIMEOUT_KEEP_ALIVE=120
```

### 3. Run

```bash
python app.py
```

The server starts at **http://localhost:8000**.

| URL | Description |
|---|---|
| `http://localhost:8000/` | Frontend console |
| `http://localhost:8000/docs` | Swagger UI (interactive API docs) |
| `http://localhost:8000/redoc` | ReDoc (alternative API docs) |

---

## Docker

### Build and run

```bash
docker compose up --build
```

The `docker-compose.yml` mounts `skills/agents/` as a read-only volume, so persona files can be updated without rebuilding the image.

### Health check

The container includes a built-in health check that polls `/api/health` every 30 seconds.

---

## API Reference

### `GET /api/health`

Returns server and agent readiness status.

### `GET /api/agents`

Lists available agent personas, the default agent, and valid output formats.

### `POST /api/query`

Main query endpoint. Accepts `multipart/form-data`.

| Field | Type | Required | Description |
|---|---|---|---|
| `query` | string | Yes | The question or task |
| `agent_type` | string | No | Persona to use (e.g. `architect`, `developer`) |
| `output_format` | string | No | `md`, `html`, or `both` |
| `files` | file(s) | No | Up to 5 files, 2 MB each (`.txt`, `.md`, `.xlsx`, `.docx`, `.pdf`) |
| `deliverable` | string | No | Deliverable / artifact type |
| `methodology` | string | No | Methodology / framework |
| `industry` | string | No | Industry / domain context |
| `constraints` | string | No | Constraints to apply |
| `target_audience` | string | No | Target audience |
| `input_type` | string | No | Input type descriptor |

**Response:**

```json
{
  "success": true,
  "html_content": "...",
  "md_content": "...",
  "output_format": "md",
  "agent_type": "architect",
  "files_processed": 1,
  "error": null
}
```

---

## Frontend Features

The single-page frontend (`ui/frontend_agents.html`) provides:

- **Agent sidebar** — Click to select a persona; default agent marked with a badge
- **Query input** — Text area with Enter-to-send (Shift+Enter for newline)
- **Preset queries** — Quick buttons for common operations (List Apps, Top 5 Cost, Modernize, etc.)
- **File upload** — Drag-and-drop with file-type validation and size limits
- **Advanced options** — Expandable panel for deliverable, methodology, industry, constraints, audience, and input type
- **Output format toggle** — Markdown / HTML / Both
- **Send to Selected** — Queries a single agent
- **Send to All** — Queries all agents in parallel for comparison
- **Compare All tab** — Side-by-side grid of responses from every persona

---

## API Testing with Bruno

The `api-collection/` folder contains a ready-to-use [Bruno](https://www.usebruno.com/) collection for testing every API endpoint. Open the folder in Bruno to get started.

### Available Requests

| # | Request | Method | Endpoint | Description |
|---|---|---|---|---|
| 1 | Health Check | `GET` | `/api/health` | Verify server and agent readiness |
| 2 | Custom Query | `POST` | `/api/query` | Send a freeform query (no agent override) |
| 3 | Query with Agent Type | `POST` | `/api/query` | Query with a specific persona and optional advanced fields |
| 4 | Query with File Upload | `POST` | `/api/query` | Upload a file for context-aware analysis |
| 5 | Query with Advanced Options | `POST` | `/api/query` | Full request with deliverable, methodology, industry, constraints, audience, and input type |
| 8 | List Agents | `GET` | `/api/agents` | List available personas and the current default |

### Example: Advanced Options Request

The "Query with Advanced Options" request demonstrates the full parameter set:

```
query:        We need to migrate our monolith to microservices
agent_type:   architect
output_format: md
deliverable:  ADR
methodology:  TOGAF
industry:     fintech
constraints:  HIPAA compliant, budget 50k, team of 3, 6 month deadline
target_audience: CTO
input_type:   requirement
```

> The `bruno/` folder contains an extended collection with numbered assessment-step workflows and enhanced query variants. These are placeholder templates for future expansion.

---

## Project Structure

```
Agent/
├── app.py                        # FastAPI backend
├── agent.py                      # LangGraph agent engine
├── config.py                     # Environment configuration
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Container image definition
├── docker-compose.yml            # Docker orchestration
├── .env                          # Environment variables (not in repo)
├── skills/
│   └── agents/                   # Agent persona definitions
│       ├── architect.md
│       ├── business_analyst.md
│       ├── developer.md
│       ├── scrum_master.md
│       ├── tester.md
│       ├── ui_developer.md
│       └── ux_expert.md
├── ui/
│   └── frontend_agents.html      # Frontend SPA
├── application_inventory/
│   └── Application_Inventory_Apex.xlsx  # Sample data file
├── api-collection/               # Bruno API test collection (active)
│   ├── bruno.json                # Collection metadata
│   ├── Health Check.bru
│   ├── Custom Query.bru
│   ├── List Agents.bru
│   ├── Query with Agent Type.bru
│   ├── Query with Advanced Options.bru
│   └── Query with File Upload.bru
└── bruno/                        # Extended Bruno collection (templates)
    ├── 01–10 numbered requests   # Assessment steps & enhanced queries
    ├── environments/
    │   └── Local.bru
    └── README.md
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | AWS Bedrock — Claude (configurable model) |
| Agent Framework | LangGraph + LangChain |
| Backend | FastAPI + Uvicorn |
| File Parsing | openpyxl (Excel), python-docx (Word), pypdf (PDF) |
| Frontend | Vanilla HTML/CSS/JS (self-contained SPA) |
| Containerization | Docker + Docker Compose |
| API Testing | Bruno |
