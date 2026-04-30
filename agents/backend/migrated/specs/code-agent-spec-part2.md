# Code Generation Spec (Part 2 of 2) — File Specs

## File Specs

---

### `src/types.ts` → `migrated/types.py`
- Module name: `types`
- Classes:
  - `MigrationFile` — dataclass: `source_path: str`, `target_path: str`, `description: str`, `action: Literal['convert','copy'] = 'convert'`, `source_code: str | None = None`
  - `MigrationPlan` — dataclass: `source_language: str`, `target_language: str`, `framework: str | None`, `deploy_mode: Literal['none','build-only','run-locally','deploy']`, `build_command: str | None`, `run_command: str | None`, `files: list[MigrationFile]`, `steps: list[str]`
  - `GeneratedFile` — dataclass: `target_path: str`, `code: str`
  - `TestResult` — dataclass: `passed: bool`, `errors: str`
  - `AgentUpdate` — dataclass: `type: str`, `content: str`, `data: Any | None = None`
  - `JobStatus` — `Literal['running','done','error','cancelled']`
  - `JobEvent` — dataclass: `seq: int`, `type: str`, `payload: dict`
  - `JobResult` — dataclass: `status: Literal['success','failure']`, `deployed_url: str | None`, `repository_path: str | None`, `summary: str | None`, `error: str | None`
  - `StoredJob` — dataclass: `id: str`, `status: JobStatus`, `events: list[JobEvent]`, `files: dict[str,str]`, `result: JobResult | None`, `created_at: float`, `expires_at: float`, `cancel_event: asyncio.Event`
  - `ToolDefinition` — dataclass: `name: str`, `description: str`, `input_schema: dict`
  - `ToolCall` — dataclass: `id: str`, `name: str`, `input: dict`
  - `ToolResult` — dataclass: `tool_use_id: str`, `content: str`
- Type aliases:
  - `SendUpdate = Callable[[AgentUpdate], None]`
- Imports required:
  - `from __future__ import annotations`
  - `from dataclasses import dataclass, field`
  - `from typing import Any, Callable, Literal`
  - `import asyncio`
- Conversion strategy:
  TypeScript interfaces → Python `@dataclass` classes. Use `Literal` for union string types. `AbortController` → `asyncio.Event` (cancel_event). camelCase field names → snake_case. `StoredJob.controller: AbortController` → `StoredJob.cancel_event: asyncio.Event`. All other field semantics are identical.

---

### `src/agents/anthropicClient.ts` → `migrated/agents/anthropic_client.py`
- Module name: `agents.anthropic_client`
- Functions:
  - `normalize(key: str) -> str` — strips whitespace/quotes from env var values
  - `read_env_file(path: str) -> dict[str, str]` — reads a `.env` file manually into a dict
  - `resolve_foundry_config() -> tuple[str | None, str | None]` — returns `(foundry_url, foundry_key)` from env
  - `resolve_anthropic_api_key() -> str` — searches `.env`, `.env.local`, and `os.environ` for `ANTHROPIC_API_KEY`; raises `RuntimeError` if not found
  - `create_anthropic_client() -> anthropic.Anthropic` — returns a configured `anthropic.Anthropic` instance, routing through Foundry base URL if configured
- Imports required:
  - `import os`
  - `import anthropic`
  - `from dotenv import load_dotenv`
  - `from pathlib import Path`
- Conversion strategy:
  `dotenv.config()` → `load_dotenv()`. The TypeScript version searches multiple candidate `.env` paths; replicate the same search order: `../. env`, `../.env.local`, `../../.env`, `../../.env.local`, `cwd/.env`. `createAnthropicClient()` → `create_anthropic_client()`. Foundry proxy: set `base_url=foundry_url` on the `anthropic.Anthropic(...)` constructor when `FOUNDRY_API_URL` is set.

---

### `src/agents/tools.ts` → `migrated/agents/tools.py`
- Module name: `agents.tools`
- Classes:
  - `VirtualFS` — dict-backed in-memory filesystem: `files: dict[str, str]`
- Functions:
  - `create_virtual_fs(files: dict[str, str]) -> VirtualFS` — wraps a files dict in a VirtualFS
  - `analyze_cobol(source: str) -> dict` — parses COBOL source text, returns structured JSON with paragraphs, data items, PERFORM graph, COPY statements
  - `analyze_python(source: str) -> dict` — parses Python source, returns imports, classes, functions, exports
  - `analyze_java(source: str) -> dict` — parses Java source, returns imports, class declarations, method signatures
  - `analyze_javascript(source: str) -> dict` — parses JS/TS source, returns imports, classes, functions, exports
  - `analyze_file_content(path: str, content: str) -> dict` — dispatches to the correct language analyzer based on file extension
  - `execute_tool(name: str, input: dict, workspace_path: str, vfs: VirtualFS | None) -> str` — executes a named tool and returns its string result
  - `pic_to_type(pic: str) -> str` — converts a COBOL PIC clause string to a type label
- Module-level constant:
  - `TOOL_DEFINITIONS: list[dict]` — list of tool definition dicts matching the Anthropic tool-use schema. Tools: `read_file`, `write_file`, `list_directory`, `search_files`, `analyze_file`, `run_command`
- Imports required:
  - `import os`
  - `import re`
  - `import json`
  - `import subprocess`
  - `from pathlib import Path`
  - `from dataclasses import dataclass, field`
  - `from agents.types import ToolDefinition, ToolCall`
- Conversion strategy:
  The TypeScript `executeTool` switch statement → Python `execute_tool` function with `if/elif` dispatch on `name`. `spawn` for `run_command` → `subprocess.run(..., capture_output=True, text=True)`. VirtualFS is a simple `@dataclass` with a `files: dict[str,str]` field. All tool definitions must preserve their exact `name`, `description`, and `input_schema` fields verbatim — Claude reads these names to decide which tool to call.

---

### `src/agents/PlanningAgent.ts` → `migrated/agents/planning_agent.py`
- Module name: `agents.planning_agent`
- Functions:
  - `cache_last_user_message(messages: list[dict]) -> list[dict]` — adds `cache_control: {"type": "ephemeral"}` to the last user message for prompt caching
  - `is_test_file(path: str) -> bool` — returns True for test/spec/fixture paths
  - `is_noisy_file(path: str) -> bool` — returns True for lock files, build artifacts, IDE config
  - `build_filtered_file_tree(workspace_path: str) -> str` — walks disk, returns filtered tree string
  - `build_filtered_file_tree_from_vfs(files: dict[str,str]) -> str` — same but from in-memory VFS
  - `detect_language(files: dict[str,str] | None, workspace_path: str) -> str` — heuristic language detection from file extensions
  - `load_skill(skill_name: str) -> str` — reads `agents/skills/{skill_name}.md` relative to this file
  - `build_system_prompt(mode: str, language: str) -> str` — assembles the Claude system prompt from skill files
  - `extract_json(text: str) -> dict` — extracts the first JSON object from a Claude response string
  - `run_planning_agent(prompt: str, workspace_path: str, on_update: SendUpdate, signal: asyncio.Event | None, files: dict[str,str] | None, extra_context: str | None, mode: str) -> dict` — runs the full planning agentic loop; returns `{"plan": MigrationPlan, "markdown": str, "spec_files": dict[str,str]}`
- Imports required:
  - `import os, re, json, asyncio`
  - `from pathlib import Path`
  - `import anthropic`
  - `from agents.types import MigrationPlan, MigrationFile, SendUpdate`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool, VirtualFS, create_virtual_fs`
  - `from agents.anthropic_client import create_anthropic_client`
- Conversion strategy:
  The TypeScript agentic loop (`while true` + tool-use handling) → Python `async def` with `await client.messages.create(...)`. Anthropic SDK streaming: use `with client.messages.stream(...) as stream` for token events, or non-streaming for tool-use loops. `AbortSignal` → check `signal.is_set()` (asyncio.Event) at each loop iteration. `loadSkill` reads from `Path(__file__).parent / "skills" / f"{skill_name}.md"`. The function must return a plain dict (not a dataclass) so it can be JSON-serialised by the server. Mode values: `'migration'`, `'greenfield'`, `'brownfield'`.

---

### `src/agents/CodingAgent.ts` → `migrated/agents/coding_agent.py`
- Module name: `agents.coding_agent`
- Functions:
  - `cache_last_user_message(messages: list[dict]) -> list[dict]` — same as in planning_agent
  - `load_skill(skill_name: str) -> str` — reads skill markdown file
  - `language_key(language: str) -> str` — normalises language name to a skill file key (e.g. `"Python"` → `"python"`)
  - `load_language_skill(language: str) -> str` — loads `agents/skills/languages/{lang}.md` if it exists
  - `build_system_prompt(plan: MigrationPlan, error_context: str | None) -> str` — assembles system prompt from coding.md + database.md + language skill
  - `run_coding_agent_for_file(plan: MigrationPlan, file: MigrationFile, workspace_path: str, on_update: SendUpdate, error_context: str | None, signal: asyncio.Event | None, files: dict[str,str] | None) -> GeneratedFile` — runs the coding agentic loop for a single file; returns a `GeneratedFile`
- Imports required:
  - `import os, asyncio`
  - `from pathlib import Path`
  - `import anthropic`
  - `from agents.types import MigrationPlan, MigrationFile, GeneratedFile, SendUpdate`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool, VirtualFS, create_virtual_fs`
  - `from agents.anthropic_client import create_anthropic_client`
- Conversion strategy:
  Same agentic loop pattern as PlanningAgent. The coding agent receives a single `MigrationFile` and must return a `GeneratedFile(target_path, code)`. The agent calls `write_file` tool internally; intercept that tool call to capture the generated code rather than writing to disk. `error_context` is injected into the system prompt when retrying after a build/test failure.

---

### `src/agents/BuilderAgent.ts` → `migrated/agents/builder_agent.py`
- Module name: `agents.builder_agent`
- Functions:
  - `load_skill(skill_name: str) -> str` — reads skill markdown
  - `is_docker_progress_noise(line: str) -> bool` — returns True for Docker layer-download progress lines to suppress from SSE output
  - `run_command_streaming(cmd: list[str], cwd: str, on_update: SendUpdate) -> str` — runs a subprocess, streams stdout/stderr lines as `build_output` events, returns full output
  - `run_builder_agent(plan: MigrationPlan, workspace_path: str, on_update: SendUpdate) -> None` — runs the builder agentic loop; calls `docker compose build` and `docker compose up -d`
- Imports required:
  - `import os, asyncio, subprocess`
  - `from pathlib import Path`
  - `import anthropic`
  - `from agents.types import MigrationPlan, SendUpdate, ToolCall`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
- Conversion strategy:
  TypeScript `spawn` with event listeners → Python `subprocess.Popen` with line-by-line stdout/stderr reading, or `asyncio.create_subprocess_exec`. The builder agent reads `migrated/specs/deployment-spec.md`, writes `Dockerfile` and `docker-compose.yml`, then shells out to `docker compose`. Always use `docker compose` (v2, with space) — never `docker-compose`.

---

### `src/agents/TestingAgent.ts` → `migrated/agents/testing_agent.py`
- Module name: `agents.testing_agent`
- Functions:
  - `load_skill(skill_name: str) -> str` — reads skill markdown
  - `is_docker_progress_noise(line: str) -> bool` — same as BuilderAgent
  - `run_command_streaming(cmd: list[str], cwd: str, on_update: SendUpdate) -> str` — same as BuilderAgent
  - `parse_result(text: str) -> TestResult` — parses `RESULT: PASSED` / `RESULT: FAILED\nREASON: ...` from agent output
  - `reconcile_result(events: list[AgentUpdate]) -> TestResult` — derives final TestResult from all emitted events
  - `run_testing_agent(plan: MigrationPlan, workspace_path: str, on_update: SendUpdate) -> TestResult` — runs the testing agentic loop; returns `TestResult`
- Imports required:
  - `import os, asyncio, subprocess`
  - `from pathlib import Path`
  - `import anthropic`
  - `from agents.types import MigrationPlan, TestResult, SendUpdate, ToolCall, AgentUpdate`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
- Conversion strategy:
  Same pattern as BuilderAgent. The testing agent reads `migrated/specs/test-spec.md`, discovers test files, runs the appropriate test runner, and parses the output into a `TestResult`. The `parse_result` function must scan for the exact string `RESULT: PASSED` or `RESULT: FAILED`.

---

### `src/agents/ConversationAgent.ts` → `migrated/agents/conversation_agent.py`
- Module name: `agents.conversation_agent`
- Functions:
  - `extract_github_url(text: str) -> str | None` — regex-extracts the first GitHub URL from a string
  - `clone_github_repo(url: str, workspace_path: str, on_update: SendUpdate) -> str` — shells out to `git clone --depth 1 <url> <dest>`, returns the cloned path
  - `classify_intent(prompt: str, history: list[dict]) -> dict` — calls Claude to classify prompt as `{"intent": "migration"|"conversation"|"greenfield"|"brownfield", "confidence": float}`
  - `run_conversation_agent(prompt: str, workspace_path: str, on_update: SendUpdate, history: list[dict], signal: asyncio.Event | None, clone_info: dict | None) -> str` — runs a conversational Claude loop; returns the assistant reply string
- Imports required:
  - `import os, re, asyncio, subprocess`
  - `from pathlib import Path`
  - `import anthropic`
  - `from agents.types import SendUpdate`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
- Conversion strategy:
  `extractGitHubUrl` → `extract_github_url` using the same regex: `r'https?://github\.com/[\w.\-]+/[\w.\-]+'`. `cloneGitHubRepo` → `clone_github_repo` using `subprocess.run(['git','clone','--depth','1', url, dest])`. `classifyIntent` must return a plain dict with keys `intent` and `confidence` (float 0–1).

---

### `src/orchestrator.ts` → `migrated/orchestrator.py`
- Module name: `orchestrator`
- Classes:
  - `MigrationLogger` — writes a markdown migration log to `{workspace}/{output_dir}/.construct-migration-log.md`; methods: `log_plan`, `log_plan_cancelled`, `log_file_converted`, `log_file_skipped`, `log_file_copied`, `log_test_result`, `log_error`, `log_done`
  - `Orchestrator` — main orchestration class
- Functions (module-level helpers):
  - `create_migration_branch(cloned_path: str) -> None` — creates or checks out `construct-migration` git branch
  - `commit_and_push(cwd: str, commit_msg: str, should_push: bool, on_update: SendUpdate) -> None`
  - `parse_owner_repo(url: str) -> dict | None` — returns `{"owner": str, "repo": str}` or None
  - `github_api(path: str, token: str, method: str, body: dict | None) -> dict` — calls GitHub REST API
  - `fork_and_setup_branch(cloned_path: str, repo_url: str, token: str, on_update: SendUpdate) -> str`
  - `summarise_test_errors(errors: str) -> str` — extracts a one-line summary from test output
  - `requires_rebuild(error_context: str, defs: list[MigrationFile]) -> bool`
  - `normalize_plan_relative(rel: str) -> str`
  - `abs_in_workspace(workspace_root: str, relative: str) -> str`
  - `read_file_for_display(source_path: str, workspace_root: str) -> str`
  - `write_generated_files(files: list[GeneratedFile], workspace_root: str) -> None`
- `Orchestrator` methods:
  - `__init__(self)` — initialises `self._history: list[dict] = []`
  - `_append_history(self, user_prompt: str, response: str) -> None` — appends to history, trims to last 20 entries
  - `async run(self, user_prompt: str, workspace_root_path: str, on_update: SendUpdate, signal: asyncio.Event | None, github_token: str | None, files: dict[str,str] | None, stream_output: bool, extra_context: str | None, is_greenfield: bool, is_brownfield: bool) -> None` — full orchestration pipeline
- Imports required:
  - `import os, re, asyncio, subprocess, json`
  - `from pathlib import Path`
  - `import httpx`
  - `import anthropic`
  - `from agents.types import MigrationPlan, MigrationFile, GeneratedFile, SendUpdate, AgentUpdate`
  - `from agents.planning_agent import run_planning_agent`
  - `from agents.coding_agent import run_coding_agent_for_file`
  - `from agents.builder_agent import run_builder_agent`
  - `from agents.testing_agent import run_testing_agent`
  - `from agents.conversation_agent import classify_intent, run_conversation_agent, extract_github_url, clone_github_repo`
- Conversion strategy:
  `AbortController` / `AbortSignal` → `asyncio.Event` (cancel_event). Check `signal.is_set()` instead of `signal.aborted`. `fetch()` for GitHub API → `httpx.AsyncClient`. `fs/promises` → `aiofiles` or `asyncio.to_thread(Path(...).write_text, ...)`. `execFileAsync` → `asyncio.create_subprocess_exec`. The `INFRA_BASENAMES` set stays identical. `MAX_FIX_CYCLES = 2` stays identical. The `remoteMode` flag logic stays identical: `remote_mode = stream_output or use_vfs`. All `onUpdate` calls → `on_update(AgentUpdate(...))`. The `file_content` event data dict must have keys `targetPath` and `code` (camelCase) to match the API contract consumed by clients.

---

### `src/server.ts` → `migrated/main.py`
- Module name: `main`
- Framework: FastAPI with Uvicorn
- Key objects:
  - `app = FastAPI()` — main application instance
  - `jobs: dict[str, StoredJob]` — in-memory job store (module-level dict)
  - `job_waiters: dict[str, set[asyncio.Queue]]` — SSE subscriber queues per job
  - `uploads: dict[str, dict]` — temporary upload store (uploadId → {files, expires_at})
- Route handlers (map directly from TypeScript handlers):
  - `GET /health` → `handle_health()` — no auth
  - `POST /upload` → `handle_upload(request: Request)` — auth required
  - `POST /jobs` → `handle_create_job(request: Request)` — auth required; returns 202
  - `GET /jobs/{job_id}/stream` → `handle_job_stream(job_id: str, cursor: int = 0)` — SSE; auth required
  - `GET /jobs/{job_id}` → `handle_job_status(job_id: str)` — auth required
  - `GET /jobs/{job_id}/files` → `handle_job_files(job_id: str)` — auth required
  - `GET /jobs/{job_id}/files/{file_path:path}` → `handle_job_file(job_id: str, file_path: str)` — auth required; returns `text/plain`
  - `DELETE /jobs/{job_id}` → `handle_delete_job(job_id: str)` — auth required; returns 204
  - `POST /migrate` → `handle_migrate(request: Request)` — SSE; auth required
  - `POST /plan` → `handle_plan(request: Request)` — SSE; auth required
  - `POST /chat` → `handle_chat(request: Request)` — SSE; auth required
  - `POST /convert` → `handle_convert(request: Request)` — SSE; auth required
  - `POST /build` → `handle_build(request: Request)` — SSE; auth required
  - `POST /test` → `handle_test(request: Request)` — SSE; auth required
- Helper functions:
  - `require_api_key(request: Request) -> bool` — checks `X-API-Key` header against `SERVER_API_KEY` env var
  - `extract_zip(data: bytes) -> dict[str, str]` — uses `zipfile.ZipFile` (stdlib) instead of shelling out to `unzip`
  - `read_dir_to_map(directory: str) -> dict[str, str]` — walks disk, returns text file map
  - `fetch_doc(url_or_path: str) -> str` — fetches URL with `httpx` or reads local file
  - `build_extra_context(spec_doc: str | None, supporting_docs: list[str] | None) -> str | None`
  - `push_event(job: StoredJob, type: str, payload: dict) -> None` — appends event and notifies SSE queues
  - `make_job_on_update(job: StoredJob) -> SendUpdate`
  - `build_job_result(job: StoredJob) -> JobResult`
  - `create_job() -> StoredJob`
  - `cleanup_jobs()` — called by background task every 10 minutes; removes expired jobs
  - `cleanup_uploads()` — called by background task every 5 minutes
- Imports required:
  - `import os, uuid, asyncio, zipfile, json, re, shutil, tempfile`
  - `from pathlib import Path`
  - `from typing import Any`
  - `import httpx`
  - `from fastapi import FastAPI, Request, Response, HTTPException, Depends`
  - `from fastapi.responses import StreamingResponse, PlainTextResponse, JSONResponse`
  - `from fastapi.middleware.cors import CORSMiddleware`
  - `from dotenv import load_dotenv`
  - `from orchestrator import Orchestrator`
  - `from agents.types import SendUpdate, MigrationPlan, MigrationFile, StoredJob, JobResult, AgentUpdate`
  - `from agents.planning_agent import run_planning_agent`
  - `from agents.coding_agent import run_coding_agent_for_file`
  - `from agents.builder_agent import run_builder_agent`
  - `from agents.testing_agent import run_testing_agent`
  - `from agents.conversation_agent import run_conversation_agent, classify_intent`
- Conversion strategy:
  - **HTTP server**: Replace Node's `http.createServer` with FastAPI routes. Add `CORSMiddleware` with `allow_origins=["*"]`, `allow_methods=["*"]`, `allow_headers=["*"]`.
  - **SSE responses**: Use `fastapi.responses.StreamingResponse` with `media_type="text/event-stream"`. Each SSE chunk: `f"id: {seq}\nevent: {type}\ndata: {json.dumps(payload)}\n\n"`. Use `asyncio.Queue` per subscriber instead of callback sets.
  - **Auth**: Implement as a FastAPI `Depends` dependency function `require_api_key`.
  - **Job store**: Module-level `dict`. Background cleanup via `asyncio.create_task` in `@app.on_event("startup")`.
  - **Zip extraction**: Use `zipfile.ZipFile(io.BytesIO(data))` — no shell `unzip` needed.
  - **`extract_zip`**: CRITICAL — the TypeScript version shells out to `unzip`. In Python use `zipfile.ZipFile` from stdlib. Skip binary files by catching `UnicodeDecodeError` when decoding bytes.
  - **Body size limit**: Enforce 50 MB max body in middleware or per-route.
  - **Response field names**: All JSON response field names must match the API Contracts section exactly (camelCase where specified: `jobId`, `streamUrl`, `filesUrl`, `uploadId`, `fileCount`, `createdAt`, `expiresAt`).
  - **`file_content` event**: When intercepting `file_content` updates in `make_job_on_update`, the `data` dict keys must be `targetPath` and `code` (camelCase) — clients depend on these exact names.
  - **Background jobs**: Use `asyncio.create_task(orchestrator.run(...))` for non-blocking job execution.
  - **Port/host**: Read from `PORT` (default `8000`) and `HOST` (default `0.0.0.0`) env vars. Pass to uvicorn in `if __name__ == "__main__"` block.

---

### Skill files (copy verbatim)
The following 9 files are read as plain text by the agents at runtime. Copy them with no modification:
- `src/agents/skills/planning.md` → `migrated/agents/skills/planning.md`
- `src/agents/skills/greenfield-planning.md` → `migrated/agents/skills/greenfield-planning.md`
- `src/agents/skills/brownfield-planning.md` → `migrated/agents/skills/brownfield-planning.md`
- `src/agents/skills/coding.md` → `migrated/agents/skills/coding.md`
- `src/agents/skills/building.md` → `migrated/agents/skills/building.md`
- `src/agents/skills/testing.md` → `migrated/agents/skills/testing.md`
- `src/agents/skills/database.md` → `migrated/agents/skills/database.md`
- `src/agents/skills/languages/cobol.md` → `migrated/agents/skills/languages/cobol.md`
- `src/agents/skills/languages/java.md` → `migrated/agents/skills/languages/java.md`
- `src/agents/skills/languages/python.md` → `migrated/agents/skills/languages/python.md`

Load pattern in Python agents:
```python
skill_path = Path(__file__).parent / "skills" / f"{skill_name}.md"
return skill_path.read_text(encoding="utf-8")
```

---

### `(new)` → `migrated/requirements.txt`
- sourcePath: (empty — generate fresh)
- Content:
```
fastapi==0.111.0
uvicorn[standard]==0.29.0
anthropic==0.28.0
python-dotenv==1.0.1
python-multipart==0.0.9
httpx==0.27.0
aiofiles==23.2.1
```
- All packages verified to exist on PyPI. No npm package names carried over.

---

### `(new)` → `migrated/agents/__init__.py`
- Empty file — makes `agents/` a Python package so imports work.

---

## Migration Risk Register

| Risk | Severity | Mitigation |
|------|----------|------------|
| SSE streaming: Node's `res.write()` is synchronous; FastAPI SSE requires async generators | HIGH | Use `asyncio.Queue` per subscriber; `StreamingResponse` with an async generator that awaits the queue |
| `AbortController` / `AbortSignal` → `asyncio.Event`: semantics differ (signal fires once; event can be checked repeatedly) | HIGH | Replace every `signal.aborted` check with `signal.is_set()`; pass the same `asyncio.Event` through all async calls |
| Job store concurrency: TypeScript is single-threaded; Python with asyncio is also single-threaded but `asyncio.create_task` introduces interleaving | MEDIUM | Keep job store as a plain module-level dict; only mutate it from the event loop thread |
| `child_process.spawn` streaming → `asyncio.create_subprocess_exec`: stdout/stderr must be read in async tasks to avoid deadlock | MEDIUM | Use `asyncio.create_subprocess_exec` with `PIPE`; read stdout and stderr concurrently with `asyncio.gather` |
| `unzip` shell call → `zipfile.ZipFile`: binary files silently skipped in TS via try/catch; must replicate in Python | LOW | Wrap `zf.read(name).decode('utf-8')` in try/except `UnicodeDecodeError` |
| Skill file paths: TypeScript uses `__dirname`; Python uses `Path(__file__).parent` | LOW | Use `Path(__file__).parent / "skills" / name` consistently in all agents |
| camelCase JSON keys: FastAPI by default serialises Pydantic models as snake_case | MEDIUM | Use `JSONResponse(content={...})` with manually constructed dicts using camelCase keys, OR configure Pydantic with `alias_generator=to_camel` |
| `fetch()` (Node built-in) → `httpx.AsyncClient`: must use async context manager | LOW | Use `async with httpx.AsyncClient() as client:` for all GitHub API calls |
