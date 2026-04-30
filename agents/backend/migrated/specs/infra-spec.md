# Infrastructure Spec

## Runtime
- Language: Python 3.11
- Base image: python:3.11-slim

## Dependencies

```
fastapi==0.111.0
uvicorn[standard]==0.29.0
anthropic==0.28.0
python-dotenv==1.0.1
python-multipart==0.0.9
httpx==0.27.0
aiofiles==23.2.1
```

### Dependency Mapping Notes (TypeScript → Python)

| TypeScript (npm)         | Python (PyPI) equivalent          | Notes |
|--------------------------|-----------------------------------|-------|
| `@anthropic-ai/sdk`      | `anthropic==0.28.0`               | Official Anthropic Python SDK — exists on PyPI |
| `dotenv`                 | `python-dotenv==1.0.1`            | Loads `.env` files |
| `http` (stdlib)          | `fastapi` + `uvicorn`             | Node's built-in HTTP server → FastAPI + Uvicorn |
| `child_process`          | `asyncio.subprocess` (stdlib)     | Standard library — no package needed |
| `crypto` (stdlib)        | `uuid`, `hashlib` (stdlib)        | Standard library — no package needed |
| `fs`, `path`, `os`       | `pathlib`, `os`, `shutil` (stdlib)| Standard library — no package needed |
| `util.promisify`         | `asyncio` (stdlib)                | Standard library — no package needed |

**No cross-ecosystem package name collisions.** All npm-only packages (`dotenv`, `@anthropic-ai/sdk`) have been mapped to their verified PyPI equivalents.

## Network
- Port: 8000
- Protocol: HTTP (REST + Server-Sent Events)

## Environment Variables

- Name: `ANTHROPIC_API_KEY`
  - Purpose: Authenticates all calls to the Anthropic Claude API (used by every agent)
  - Example: `ANTHROPIC_API_KEY=sk-ant-api03-...`

- Name: `SERVER_API_KEY`
  - Purpose: Optional bearer token that clients must supply in the `X-API-Key` header. If unset, the server runs in unauthenticated dev mode.
  - Example: `SERVER_API_KEY=my-secret-key`

- Name: `PORT`
  - Purpose: TCP port the HTTP server listens on. Defaults to `8000`.
  - Example: `PORT=8000`

- Name: `HOST`
  - Purpose: Bind address for the HTTP server. Defaults to `0.0.0.0`.
  - Example: `HOST=0.0.0.0`

- Name: `OUTPUT_DIR`
  - Purpose: Subdirectory (relative to workspace root) where migrated files are written. Defaults to `migrated`.
  - Example: `OUTPUT_DIR=migrated`

- Name: `FOUNDRY_API_URL` *(optional)*
  - Purpose: If set, routes Anthropic API calls through an internal Foundry proxy instead of api.anthropic.com.
  - Example: `FOUNDRY_API_URL=https://foundry.internal/anthropic`

- Name: `FOUNDRY_API_KEY` *(optional)*
  - Purpose: API key for the Foundry proxy (used only when `FOUNDRY_API_URL` is set).
  - Example: `FOUNDRY_API_KEY=foundry-key-...`

## External Services

- **Anthropic Claude API** (`https://api.anthropic.com`) — All five agents (Planning, Coding, Builder, Testing, Conversation) call Claude via the Anthropic SDK. Requires `ANTHROPIC_API_KEY`.
- **GitHub API** (`https://api.github.com`) — Used by the Orchestrator to fork repositories and create pull-request branches when a `githubToken` is provided. Optional; only invoked when the user supplies a GitHub URL and token.
- **Git CLI** — The server shells out to `git clone`, `git checkout`, `git add`, `git commit`, `git push`. Git must be installed in the container.
- **Docker CLI** — The BuilderAgent shells out to `docker compose build` and `docker compose up`. Docker must be available in the container (Docker-in-Docker or host socket mount).
- **`unzip` CLI** — Used by `extractZip()` in `server.ts` to unpack uploaded zip archives. Must be installed in the container.
