# ITSM A2A Orchestrator Agent

An Agent-to-Agent (A2A) protocol-compliant orchestrator agent for ITSM incident resolution. This agent analyzes ITSM tickets, finds similar past resolutions from enterprise knowledge, identifies code fixes, and applies them via GitHub with user approval.

## Architecture

```
Integration Hub (Execution Service)
    │
    ▼ (A2A JSON-RPC 2.0)
ITSM Orchestrator Agent
    ├── Ticket Analyzer → Enterprise Memory (RAG)
    ├── Code Analyzer → GitHub API (read files)
    ├── Fix Planner → LLM (Claude/GPT)
    └── Code Fixer → GitHub API (branch + commit + PR)
```

## A2A Protocol

- **Discovery**: `GET /.well-known/agent.json`
- **Execution**: `POST /a2a` (JSON-RPC 2.0 `message/send`)

## Skills

| Skill ID | Description |
|----------|-------------|
| `itsm-ticket-analysis` | Analyze ITSM tickets and find similar resolutions |
| `code-fix-planning` | Generate fix plans from ticket context |
| `code-fix-execution` | Apply code fixes and commit to GitHub |
| `github-integration` | Clone, branch, modify, commit, push, create PR |

## Setup

```bash
pip install -r requirements.txt
```

## Configuration

```env
AGENT_PORT=8082
ENTERPRISE_MEMORY_BASE_URL=http://localhost:8080
GITHUB_TOKEN=ghp_your_token_here
LLM_API_URL=http://localhost:4000
LLM_API_KEY=your-llm-key
LLM_MODEL=bedrock-claude-sonnet-4-5
```

## Running

```bash
python -m app.main
```

## Docker

```bash
docker build -t itsm-orchestrator-agent .
docker run -p 8082:8082 --env-file .env itsm-orchestrator-agent
```
