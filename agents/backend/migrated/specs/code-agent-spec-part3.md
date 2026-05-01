# Code Generation Spec (Part 3 of 3)

## File Specs

---

### `src/types.ts` → `migrated/types.py`
- Module name: `types`
- Classes:
  - `MigrationFile` — dataclass: `source_path`, `target_path`, `description`, `action` (Literal['convert','copy'] | None), `source_code` (str | None)
  - `MigrationPlan` — dataclass: `source_language`, `target_language`, `framework` (str|None), `deploy_mode` (Literal['none','build-only','run-locally','deploy']), `build_command` (str|None), `run_command` (str|None), `files` (list[MigrationFile]), `steps` (list[str])
  - `GeneratedFile` — dataclass: `target_path`, `code`
  - `TestResult` — dataclass: `passed` (bool), `errors` (str)
  - `AgentUpdate` — dataclass: `type` (str), `content` (str), `data` (Any | None)
  - `JobStatus` — `Literal['running','done','error','cancelled']`
  - `JobEvent` — dataclass: `seq` (int), `type` (str), `payload` (dict)
  - `JobResult` — dataclass: `status` (Literal['success','failure']), `deployed_url` (str|None), `repository_path` (str|None), `summary` (str|None), `error` (str|None)
  - `StoredJob` — dataclass: `id` (str), `status` (JobStatus), `events` (list[JobEvent]), `files` (dict[str,str]), `result` (JobResult|None), `created_at` (float), `expires_at` (float), `cancel_event` (asyncio.Event)
  - `ToolDefinition` — dataclass: `name`, `description`, `input_schema` (dict)
  - `ToolCall` — dataclass: `id`, `name`, `input` (dict[str,Any])
  - `ToolResult` — dataclass: `tool_use_id`, `content`
- `SendUpdate` — `Callable[[AgentUpdate], None]`
- Imports required: `from dataclasses import dataclass, field`, `from typing import Any, Callable, Literal, Optional`
- Conversion strategy:
  - TypeScript interfaces → Python `@dataclass` classes.
  - `AbortController` → `asyncio.Event` named `cancel_event` on `StoredJob`. Callers check `cancel_event.is_set()` instead of `signal.aborted`.
  - `StoredJob.controller: AbortController` → `StoredJob.cancel_event: asyncio.Event`.
  - All camelCase field names → snake_case (e.g. `sourcePath` → `source_path`, `createdAt` → `created_at`).
  - Use `from __future__ import annotations` at top for forward references.

---

### `src/agents/anthropicClient.ts` → `migrated/agents/anthropic_client.py`
- Module name: `agents.anthropic_client`
- Functions:
  - `normalize(value: str | None) -> str | None` — strips whitespace; returns None if empty
  - `read_env_file(env_path: str) -> dict[str, str]` — parses a `.env` file using `dotenv.dotenv_values()`
  - `resolve_foundry_config() -> dict | None` — reads `AZURE_FOUNDRY_API_KEY` + `AZURE_FOUNDRY_ENDPOINT` from env
  - `resolve_anthropic_api_key() -> str | None` — checks `ANTHROPIC_API_KEY`, `CLAUDE_API_KEY` from env and `.env` file candidates
  - `create_anthropic_client() -> anthropic.Anthropic` — returns configured Anthropic client
- Imports required:
  - `import os`, `import anthropic`, `from pathlib import Path`, `from dotenv import dotenv_values`
- Conversion strategy:
  - `process.env.X` → `os.environ.get("X")`
  - `__dirname` → `Path(__file__).parent`
  - `process.cwd()` → `Path.cwd()`
  - `new Anthropic({ apiKey, baseURL })` → `anthropic.Anthropic(api_key=api_key, base_url=base_url)`
  - `.env` candidate paths: `[Path.cwd()/".env"`, `Path.cwd()/".env.local"`, `Path(__file__).parent.parent.parent/".env"`, same with `.env.local`]
  - `dotenv.parse(fs.readFileSync(...))` → `dotenv_values(env_path)`

---

### `src/agents/tools.ts` → `migrated/agents/tools.py`
- Module name: `agents.tools`
- Classes:
  - `VirtualFS` — dataclass with `files: dict[str, str]` and `writes: dict[str, str]`
- Functions:
  - `create_virtual_fs(files: dict[str, str]) -> VirtualFS`
  - `pic_to_type(pic: str) -> str` — COBOL PIC clause → Python type string
  - `analyze_cobol(content: str) -> dict` — parses COBOL source
  - `analyze_python(content: str) -> dict` — parses Python source
  - `analyze_java(content: str) -> dict` — parses Java source
  - `analyze_javascript(content: str) -> dict` — parses JS/TS source
  - `analyze_file_content(file_path: str, content: str) -> str` — dispatches to correct analyzer, returns JSON string
  - `execute_tool(call: ToolCall, workspace_root: str, vfs: VirtualFS | None = None) -> str` — async; dispatches tool calls
- Constants:
  - `TOOL_DEFINITIONS: list[ToolDefinition]` — list of 6 tool definitions (read_file, list_directory, write_file, run_command, analyze_file, search_files)
  - `SCAN_IGNORE: set[str]` — directories to skip during file walks
- Imports required:
  - `import os`, `import re`, `import json`, `import asyncio`, `from pathlib import Path`
  - `from dataclasses import dataclass, field`
  - `from typing import Optional`
  - `from agents.types import ToolDefinition, ToolCall` (adjust import path)
- Conversion strategy:
  - `spawn(command, { shell: true })` for `run_command` → `asyncio.create_subprocess_shell(command, cwd=workspace_root, stdout=PIPE, stderr=PIPE)` then `await proc.communicate()`. Make `execute_tool` an `async def`.
  - `fs.readdirSync` → `os.listdir` / `os.scandir`
  - `fs.readFileSync` → `Path(...).read_text(encoding='utf-8')`
  - `fs.mkdirSync(..., {recursive:true})` → `Path(...).mkdir(parents=True, exist_ok=True)`
  - `fs.writeFileSync` → `Path(...).write_text(content, encoding='utf-8')`
  - `path.join` → `os.path.join` or `Path(...) / ...`
  - `path.extname(p)` → `Path(p).suffix`
  - The `TOOL_DEFINITIONS` list must be kept identical in structure (name, description, input_schema) because these are sent verbatim to the Claude API.
  - `execute_tool` must be `async` because `run_command` uses `asyncio.create_subprocess_shell`.
  - All callers of `execute_tool` must `await` it.

---

### `src/agents/PlanningAgent.ts` → `migrated/agents/planning_agent.py`
- Module name: `agents.planning_agent`
- Classes:
  - `PlanningResult` — dataclass: `plan: MigrationPlan`, `markdown: str`, `spec_files: dict[str,str] | None`
- Functions:
  - `cache_last_user_message(messages: list[dict]) -> None` — sets `cache_control` on last user message block
  - `is_test_file(name: str) -> bool` — regex check for test file naming patterns
  - `is_noisy_file(name: str) -> bool` — regex check for minified/binary/lock files
  - `build_filtered_file_tree(workspace_root: str) -> str` — walks disk, returns filtered newline-joined path list
  - `build_filtered_file_tree_from_vfs(files: dict[str,str]) -> str` — same but from VirtualFS
  - `detect_language(file_tree: str) -> tuple[str | None, str]` — returns (lang_key, human_label)
  - `load_skill(relative_path: str) -> str` — reads markdown from `agents/skills/` relative to `__file__`
  - `build_system_prompt(lang: str | None, mode: str) -> str` — assembles system prompt from skill files
  - `extract_json(text: str) -> str` — extracts last JSON object from planning response text
  - `run_planning_agent(user_prompt, workspace_root, on_update, signal, files, extra_context, mode) -> PlanningResult` — async; main entry point
- Imports required:
  - `import re`, `import json`, `from pathlib import Path`
  - `import anthropic`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool, VirtualFS, create_virtual_fs`
  - `from agents.anthropic_client import create_anthropic_client`
  - `from types_ import MigrationPlan, SendUpdate` (note: rename module to `types_` or use `from . import types` if in package)
- Conversion strategy:
  - `signal?: AbortSignal` → `cancel_event: asyncio.Event | None = None`. Check `cancel_event.is_set()` instead of `signal.aborted`.
  - The Anthropic Python SDK's `client.messages.create()` is synchronous by default. Use `asyncio.to_thread(client.messages.create, ...)` to avoid blocking the event loop, OR use `anthropic.AsyncAnthropic` client and `await client.messages.create(...)`. **Prefer `AsyncAnthropic`** for consistency with FastAPI's async model.
  - `claude-sonnet-4-6` model name is used verbatim — keep it.
  - `MAX_TOOL_ROUNDS = 25`, `FORCE_PLAN_ROUND = 20`, `MAX_TOOLS_PER_ROUND = 5` — keep identical.
  - `cacheLastUserMessage` logic: iterate messages, delete `cache_control` from all user blocks, then set `{"type": "ephemeral"}` on the last block of the last user message. In Python dicts, `del block["cache_control"]` with a guard `if "cache_control" in block`.
  - `PRESCAN_SKIP_DIRS` set — keep identical values.
  - `loadSkill(relativePath)` → `load_skill(relative_path: str)`: `(Path(__file__).parent / "skills" / relative_path).read_text(encoding="utf-8")`
  - `extractJSON` brace-counting logic → port character-by-character loop exactly; Python strings are indexable the same way.
  - Tool execution: `await execute_tool(...)` (async).
  - `Promise.race([planningCall, timeoutPromise])` → `asyncio.wait_for(run_planning_agent_inner(...), timeout=240.0)`.

---

### `src/agents/CodingAgent.ts` → `migrated/agents/coding_agent.py`
- Module name: `agents.coding_agent`
- Functions:
  - `cache_last_user_message(messages: list[dict]) -> None` — identical to planning agent version
  - `load_skill(relative_path: str) -> str` — identical to planning agent version
  - `language_key(source_language: str) -> str | None` — maps language label to skill file key (e.g. "cobol" → "cobol", "java" → "java", "python" → "python")
  - `load_language_skill(source_language: str) -> str | None` — loads language-specific skill markdown
  - `build_system_prompt(plan: MigrationPlan, file: MigrationFile, error_context: str | None) -> str` — assembles coding system prompt
  - `run_coding_agent_for_file(plan, file, workspace_root, on_update, error_context, cancel_event, files) -> GeneratedFile` — async; main entry point
- Imports required:
  - `import re`, `import json`, `from pathlib import Path`
  - `import anthropic`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool, VirtualFS, create_virtual_fs`
  - `from agents.anthropic_client import create_anthropic_client`
  - `from types_ import MigrationPlan, MigrationFile, GeneratedFile, SendUpdate`
- Conversion strategy:
  - Same async/cancel_event pattern as PlanningAgent.
  - Use `AsyncAnthropic` client.
  - `loadSkill` / `loadLanguageSkill` → same `Path(__file__).parent / "skills"` pattern.
  - The coding agent runs a tool-use loop similar to the planning agent. Port the loop structure identically.
  - `error_context: str | None` replaces the optional `errorContext?: string` parameter.

---

### `src/agents/BuilderAgent.ts` → `migrated/agents/builder_agent.py`
- Module name: `agents.builder_agent`
- Functions:
  - `load_skill(relative_path: str) -> str` — reads skill markdown
  - `is_docker_progress_noise(line: str) -> bool` — filters noisy Docker build output lines
  - `run_command_streaming(command: str, workspace_root: str, on_update: SendUpdate) -> None` — async; spawns subprocess, streams stdout/stderr line-by-line via `on_update`
  - `run_builder_agent(plan: MigrationPlan, workspace_root: str, on_update: SendUpdate) -> None` — async; main entry point
- Imports required:
  - `import asyncio`, `import re`, `from pathlib import Path`
  - `import anthropic`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
  - `from types_ import MigrationPlan, SendUpdate, ToolCall`
- Conversion strategy:
  - `spawn(cmd, { shell: true })` with stdout/stderr piped → `asyncio.create_subprocess_shell(cmd, stdout=PIPE, stderr=PIPE, cwd=workspace_root)`.
  - Stream lines: `async for line in proc.stdout: on_update(...)`.
  - `relay` inner function → inline or a nested `async def relay(stream)` that reads lines and calls `on_update`.
  - `cmd` helper (builds shell command string) → keep as a local helper function.
  - Builder agent uses Claude with tools to decide what Docker/build commands to run, then executes them. Port the tool-use loop identically to the planning agent pattern.

---

### `src/agents/TestingAgent.ts` → `migrated/agents/testing_agent.py`
- Module name: `agents.testing_agent`
- Functions:
  - `load_skill(relative_path: str) -> str`
  - `is_docker_progress_noise(line: str) -> bool`
  - `run_command_streaming(command: str, workspace_root: str, on_update: SendUpdate) -> None` — async
  - `parse_result(text: str) -> TestResult` — parses Claude's final text into a TestResult
  - `reconcile_result(declared: TestResult, actual_output: str) -> TestResult` — cross-checks declared result with actual command output
  - `run_testing_agent(plan: MigrationPlan, workspace_root: str, on_update: SendUpdate) -> TestResult` — async; main entry point
- Imports required:
  - `import asyncio`, `import re`, `import json`, `from pathlib import Path`
  - `import anthropic`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
  - `from types_ import MigrationPlan, TestResult, SendUpdate, ToolCall`
- Conversion strategy: identical async/subprocess pattern to BuilderAgent.

---

### `src/agents/ConversationAgent.ts` → `migrated/agents/conversation_agent.py`
- Module name: `agents.conversation_agent`
- Functions:
  - `extract_github_url(text: str) -> str | None` — regex to find GitHub URL in prompt
  - `clone_github_repo(github_url: str, workspace_root: str, on_update: SendUpdate) -> str` — async; runs `git clone --depth 1`; returns cloned path
  - `classify_intent(prompt: str, history: list[dict]) -> dict` — async; calls Claude to classify as 'migration' or 'conversation' with confidence score; returns `{"intent": str, "confidence": float}`
  - `run_conversation_agent(prompt, workspace_root, on_update, history, cancel_event, clone_info) -> str` — async; runs conversational Claude loop; returns reply string
- Imports required:
  - `import asyncio`, `import re`, `from pathlib import Path`
  - `import anthropic`
  - `from agents.tools import TOOL_DEFINITIONS, execute_tool`
  - `from agents.anthropic_client import create_anthropic_client`
  - `from types_ import SendUpdate`
- Conversion strategy:
  - `execFile('git', ['clone', '--depth', '1', url, dest])` → `asyncio.create_subprocess_exec('git', 'clone', '--depth', '1', url, dest, stdout=PIPE, stderr=PIPE)` then `await proc.wait()`.
  - `clone_info` parameter: pass as `dict | None` with keys `url` and `cloned_path`.
  - `classifyIntent` returns `{intent, confidence}` — port as returning a Python dict.

---

### `src/orchestrator.ts` → `migrated/orchestrator.py`
- Module name: `orchestrator`
- Classes:
  - `MigrationLogger` — manages an in-memory log and flushes to `.construct-migration-log.md`
  - `Orchestrator` — main orchestration class with `run()` async method
- Functions (module-level helpers):
  - `create_migration_branch(cloned_path: str) -> None` — async; git branch creation
  - `commit_and_push(cwd: str, commit_msg: str, should_push: bool, on_update: SendUpdate) -> None` — async
  - `parse_owner_repo(url: str) -> dict | None` — regex parse of GitHub URL
  - `github_api(path: str, token: str, method: str = 'GET', body: dict | None = None) -> dict` — async; uses `httpx.AsyncClient`
  - `fork_and_setup_branch(cloned_path, repo_url, token, on_update) -> str` — async
  - `summarise_test_errors(errors: str) -> str` — regex extraction of test summary line
  - `requires_rebuild(error_context: str, defs: list[MigrationFile]) -> bool`
  - `normalize_plan_relative(rel: str) -> str`
  - `abs_in_workspace(workspace_root: str, relative: str) -> str`
  - `read_file_for_display(source_path: str, workspace_root: str) -> str` — async
  - `write_generated_files(files: list[GeneratedFile], workspace_root: str) -> None` — async
- Imports required:
  - `import asyncio`, `import os`, `import re`, `import json`, `from pathlib import Path`
  - `import httpx`
  - `from agents.planning_agent import run_planning_agent`
  - `from agents.coding_agent import run_coding_agent_for_file`
  - `from agents.builder_agent import run_builder_agent`
  - `from agents.testing_agent import run_testing_agent`
  - `from agents.conversation_agent import classify_intent, run_conversation_agent, extract_github_url, clone_github_repo`
  - `from types_ import MigrationPlan, MigrationFile, GeneratedFile, SendUpdate`
- Conversion strategy:
  - `fetch(url, {...})` → `httpx.AsyncClient().request(method, url, headers=..., json=body)` inside `github_api`. Use `async with httpx.AsyncClient() as client:`.
  - `AbortController` / `signal.aborted` → `cancel_event: asyncio.Event`. Check `cancel_event.is_set()` at each checkpoint.
  - `execFileAsync('git', [...], {cwd})` → `asyncio.create_subprocess_exec('git', *args, cwd=cwd, stdout=PIPE, stderr=PIPE)` then `await proc.wait()`.
  - `Promise.race([..., timeout])` → `asyncio.wait_for(coro, timeout=seconds)`.
  - `new Promise(r => setTimeout(r, 3000))` → `await asyncio.sleep(3.0)`.
  - `fs.mkdir` / `fs.writeFile` → `Path(...).mkdir(parents=True, exist_ok=True)` / `Path(...).write_text(...)`.
  - `Orchestrator._history` → `self._history: list[dict]` (list of Anthropic message param dicts).
  - `MIGRATION_BRANCH = 'construct-migration'` — keep as module-level constant.
  - `OUTPUT_DIR` → `os.environ.get('OUTPUT_DIR', 'migrated')`.
  - `INFRA_BASENAMES` set → keep identical.
  - `MAX_FIX_CYCLES = 2` — keep identical.
  - The `run()` method is a large async method; port the full control flow (intent classification → planning → coding loop → build/test cycles → git commit) step by step. Do not simplify or omit any branch.

---

### `src/server.ts` → `migrated/server.py`
- Module name: `server`
- Framework: FastAPI with Uvicorn
- Key objects:
  - `app = FastAPI()` — main application instance
  - `jobs: dict[str, StoredJob]` — in-process job store (module-level dict)
  - `job_waiters: dict[str, set[asyncio.Event]]` — SSE waiter sets per job
  - `uploads: dict[str, dict]` — temporary upload store
- Route handlers (all `async def`):
  - `handle_health() -> JSONResponse` — GET /health
  - `handle_upload(request: Request) -> JSONResponse` — POST /upload
  - `handle_create_job(request: Request) -> JSONResponse` — POST /jobs
  - `handle_job_stream(job_id: str, request: Request, cursor: int = 0)` — GET /jobs/{job_id}/stream → `StreamingResponse` with `text/event-stream`
  - `handle_job_status(job_id: str) -> JSONResponse` — GET /jobs/{job_id}
  - `handle_job_files(job_id: str) -> JSONResponse` — GET /jobs/{job_id}/files
  - `handle_job_file(job_id: str, file_path: str) -> Response` — GET /jobs/{job_id}/files/{file_path:path}
  - `handle_delete_job(job_id: str) -> Response` — DELETE /jobs/{job_id}
  - `handle_migrate(request: Request)` — POST /migrate → `StreamingResponse`
  - `handle_plan(request: Request)` — POST /plan → `StreamingResponse`
  - `handle_chat(request: Request)` — POST /chat → `StreamingResponse`
  - `handle_convert(request: Request)` — POST /convert → `StreamingResponse`
  - `handle_build(request: Request)` — POST /build → `StreamingResponse`
  - `handle_test(request: Request)` — POST /test → `StreamingResponse`
- Helper functions:
  - `require_api_key(request: Request) -> bool`
  - `create_job() -> StoredJob`
  - `push_event(job: StoredJob, type_: str, payload: dict) -> None`
  - `make_job_on_update(job: StoredJob) -> SendUpdate`
  - `build_job_result(job: StoredJob) -> JobResult`
  - `extract_zip(buffer: bytes) -> dict[str, str]`
  - `read_dir_to_map(dir_path: str) -> dict[str, str]`
  - `fetch_doc(url_or_path: str) -> str` — async; fetches URL or reads local file
  - `build_extra_context(spec_doc, supporting_docs) -> str | None` — async
  - `sse_event(type_: str, payload: dict) -> str` — formats one SSE event string
- Imports required:
  - `import asyncio`, `import os`, `import uuid`, `import json`, `import re`, `import subprocess`, `import tempfile`, `import shutil`, `from pathlib import Path`
  - `from fastapi import FastAPI, Request, Response, HTTPException`
  - `from fastapi.responses import JSONResponse, StreamingResponse`
  - `from fastapi.middleware.cors import CORSMiddleware`
  - `import httpx`
  - `from orchestrator import Orchestrator`
  - `from agents.planning_agent import run_planning_agent`
  - `from agents.coding_agent import run_coding_agent_for_file`
  - `from agents.builder_agent import run_builder_agent`
  - `from agents.testing_agent import run_testing_agent`
  - `from agents.conversation_agent import run_conversation_agent, classify_intent`
  - `from types_ import SendUpdate, MigrationPlan, MigrationFile, StoredJob, JobResult, AgentUpdate`
- Conversion strategy:
  - Add `CORSMiddleware` to `app` with `allow_origins=["*"]`, `allow_methods=["*"]`, `allow_headers=["*"]`.
  - `http.createServer` router → FastAPI route decorators (`@app.get`, `@app.post`, `@app.delete`).
  - `AbortController` per job → `asyncio.Event` stored in `StoredJob.cancel_event`.
  - SSE streaming: use `async def event_generator()` that yields formatted SSE strings, wrapped in `StreamingResponse(event_generator(), media_type="text/event-stream")`.
  - Job stream waiter pattern: use `asyncio.Event` objects in `job_waiters`. The generator `await`s the event, then flushes new events, then resets the event.
  - `setInterval` for TTL cleanup → `asyncio.create_task(cleanup_loop())` started in a FastAPI `lifespan` context manager.
  - `crypto.randomUUID()` → `str(uuid.uuid4())`.
  - `Buffer.byteLength(code, 'utf8')` → `len(code.encode('utf-8'))`.
  - `execFileSync('unzip', [...])` → `subprocess.run(['unzip', '-q', '-o', zip_path, '-d', tmp_dir], check=True)`.
  - `os.tmpdir()` → `tempfile.gettempdir()`.
  - `fs.mkdtempSync(...)` → `tempfile.mkdtemp(prefix='construct-upload-', dir=tempfile.gettempdir())`.
  - `readBody` / `readJsonBody` → `await request.body()` / `await request.json()` (FastAPI built-ins).
  - `JOB_TTL_MS = 2 * 60 * 60 * 1000` → `JOB_TTL_SECONDS = 2 * 60 * 60` (use `time.time()` instead of `Date.now()`).
  - `UPLOAD_TTL_MS = 30 * 60 * 1000` → `UPLOAD_TTL_SECONDS = 30 * 60`.
  - `DIR_SKIP` and `TEXT_EXTS` sets → keep identical values.
  - `PORT` / `HOST` read from env at module level; pass to `uvicorn.run(app, host=HOST, port=PORT)` in `if __name__ == "__main__":` block.
  - `server.listen(PORT, HOST, callback)` → `uvicorn.run(...)` in `__main__` block.
  - `fetch(url)` in `fetchDoc` → `httpx.AsyncClient().get(url)`.
  - The `makeJobOnUpdate` auto-resolve logic for `awaitApproval`, `awaitFileReview`, `awaitForkChoice` must be ported exactly — these gate the orchestrator's interactive prompts.
  - `file_content` interception in `makeJobOnUpdate`: store in `job.files[target_path]`, emit `file_synced` event.
  - Background job execution: `asyncio.create_task(orchestrator.run(...))` — do NOT `await` it in the handler; return 202 immediately.
  - `req.on('close', ...)` for SSE disconnect → check `await request.is_disconnected()` in the generator loop.
  - Startup: load `.env` files using `python-dotenv` `load_dotenv()` at module top, checking the same candidate paths as the TS version.
