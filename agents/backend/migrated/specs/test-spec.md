# Test Spec

## Test Strategy

This is a **web server** application (FastAPI + Uvicorn). Tests are split into:
1. **Unit tests** — pure function logic tested without a running server or Anthropic API
2. **Integration / smoke tests** — HTTP endpoint tests against a running Docker container

Test runner: **pytest** (with `pytest-asyncio` for async tests)

Run command:
```bash
cd migrated && python -m pytest tests/ -v --tb=short
```

---

## Unit Tests

### `migrated/types.py`
- Function / method: `MigrationFile` dataclass construction
  - Input: `MigrationFile(source_path="src/main.py", target_path="migrated/main.py", description="entry point")`
  - Expected output: object with `action == "convert"` (default), `source_code is None`
  - Edge case: `action="copy"` is accepted; any other string raises `TypeError`

- Function / method: `MigrationPlan` dataclass construction
  - Input: `MigrationPlan(source_language="TypeScript", target_language="Python", framework="FastAPI", deploy_mode="run-locally", build_command=None, run_command=None, files=[], steps=[])`
  - Expected output: object with `framework == "FastAPI"`, `deploy_mode == "run-locally"`
  - Edge case: `deploy_mode="invalid"` should raise `TypeError` (Literal enforcement)

### `migrated/agents/anthropic_client.py`
- Function / method: `normalize`
  - Input: `'  "sk-ant-key"  '`
  - Expected output: `'sk-ant-key'`
  - Edge case: empty string `""` → returns `""`

- Function / method: `resolve_anthropic_api_key`
  - Input: `ANTHROPIC_API_KEY` set in environment to `"test-key"`
  - Expected output: `"test-key"`
  - Edge case: `ANTHROPIC_API_KEY` not set and no `.env` file → raises `RuntimeError`

### `migrated/agents/tools.py`
- Function / method: `pic_to_type`
  - Input: `"9(5)"`
  - Expected output: `"integer"` (or equivalent numeric label)
  - Edge case: `"X(10)"` → `"string"`; `"9(7)V99"` → `"decimal"`

- Function / method: `is_test_file` (via `build_filtered_file_tree` logic)
  - Input: `"tests/test_main.py"`
  - Expected output: `True`
  - Edge case: `"src/main.py"` → `False`

- Function / method: `analyze_file_content` (Python branch)
  - Input: path=`"example.py"`, content=`"import os\ndef foo(): pass\n"`
  - Expected output: dict containing `{"imports": ["import os"], "functions": ["foo"]}`
  - Edge case: empty string content → returns dict with empty lists, no exception

- Function / method: `execute_tool` — `list_directory` tool
  - Input: `name="list_directory"`, `input={"path": "."}`, `workspace_path=<tmp dir>`, `vfs=None`
  - Expected output: string containing filenames in the temp directory
  - Edge case: non-existent path → returns error string, does not raise

- Function / method: `execute_tool` — `read_file` tool with VirtualFS
  - Input: `name="read_file"`, `input={"path": "hello.py"}`, `workspace_path="."`, `vfs=VirtualFS(files={"hello.py": "print('hi')"})`
  - Expected output: `"print('hi')"`
  - Edge case: file not in VFS → returns error string

### `migrated/agents/conversation_agent.py`
- Function / method: `extract_github_url`
  - Input: `"Please migrate https://github.com/acme/my-repo to Python"`
  - Expected output: `"https://github.com/acme/my-repo"`
  - Edge case: no URL in string → returns `None`

- Function / method: `extract_github_url` (edge)
  - Input: `"https://github.com/acme/my-repo.git — migrate this"`
  - Expected output: `"https://github.com/acme/my-repo.git"` (or without `.git` — match TypeScript behaviour)
  - Edge case: GitLab URL → returns `None` (regex is GitHub-specific)

### `migrated/orchestrator.py`
- Function / method: `normalize_plan_relative`
  - Input: `"  ./migrated/main.py  "`
  - Expected output: `"migrated/main.py"`
  - Edge case: `"\\migrated\\main.py"` (Windows backslashes) → `"migrated/main.py"`

- Function / method: `summarise_test_errors`
  - Input: `"FAILED tests/test_main.py::test_health - AssertionError\n2 failed, 1 passed in 0.5s"`
  - Expected output: `"2 failed, 1 passed in 0.5s"` (or the FAILED line — whichever matches first)
  - Edge case: empty string → returns `"Tests failed — see output for details"`

- Function / method: `requires_rebuild`
  - Input: `error_context="Error in Dockerfile line 5"`, `defs=[MigrationFile(source_path="", target_path="migrated/Dockerfile", description="")]`
  - Expected output: `True` (Dockerfile is an infra file → rebuild required)
  - Edge case: error mentions only `main.py` (non-infra) → `False`

- Function / method: `parse_owner_repo`
  - Input: `"https://github.com/acme/my-repo"`
  - Expected output: `{"owner": "acme", "repo": "my-repo"}`
  - Edge case: `"https://github.com/acme/my-repo.git"` → `{"owner": "acme", "repo": "my-repo"}`; non-GitHub URL → `None`

### `migrated/main.py`
- Function / method: `extract_zip`
  - Input: bytes of a valid zip archive containing one file `hello.txt` with content `"world"`
  - Expected output: `{"hello.txt": "world"}`
  - Edge case: zip containing a binary file (e.g. a PNG) → binary file is skipped, text files still returned

- Function / method: `build_job_result` (with a completed job)
  - Input: `StoredJob` with `status="done"` and one `done` event with `content="Migration complete."`
  - Expected output: `JobResult(status="success", summary="Migration complete.", deployed_url=None, error=None)`
  - Edge case: job with `status="error"` and one `error` event → `JobResult(status="failure", error=<error content>)`

- Function / method: `require_api_key`
  - Input: request with header `X-API-Key: correct-key`, `SERVER_API_KEY="correct-key"`
  - Expected output: `True` (passes)
  - Edge case: wrong key → raises `HTTPException(status_code=401)`; `SERVER_API_KEY` not set → always returns `True` (dev mode)

---

## Integration / Smoke Tests

Start the server with Docker Compose before running these tests:
```bash
docker compose -f migrated/docker-compose.yml up -d
sleep 3
```

### Health check (no auth)
- Method: GET
- Path: `/health`
- Request body: none
- Expected status code: 200
- Expected response fields: `{"status": "ok", "extension": "construct-migrator", "version": "0.0.1"}`

### Auth rejection
- Method: GET
- Path: `/jobs/nonexistent-id`
- Headers: `X-API-Key: wrong-key` (when `SERVER_API_KEY` is set)
- Expected status code: 401
- Expected response field: `{"error": "Unauthorized: provide your API key in the X-API-Key header"}`

### Upload zip
- Method: POST
- Path: `/upload`
- Headers: `Content-Type: application/json`, `X-API-Key: <SERVER_API_KEY>`
- Request body: `{"zip": "<base64 of a minimal zip>"}` (generate a zip of one text file in the test)
- Expected status code: 200
- Expected response fields: `{"uploadId": "<uuid>", "fileCount": 1}`

### Create job (minimal)
- Method: POST
- Path: `/jobs`
- Headers: `Content-Type: application/json`, `X-API-Key: <SERVER_API_KEY>`
- Request body: `{"prompt": "Analyse this codebase", "files": {"hello.py": "print('hi')"}}`
- Expected status code: 202
- Expected response fields: `{"jobId": "<uuid>", "streamUrl": "/jobs/<uuid>/stream", "filesUrl": "/jobs/<uuid>/files"}`

### Get job status
- Method: GET
- Path: `/jobs/{jobId}` (use jobId from previous test)
- Headers: `X-API-Key: <SERVER_API_KEY>`
- Expected status code: 200
- Expected response fields: `{"jobId": "<uuid>", "status": "running" | "done" | "error", "fileCount": 0}`

### Delete job
- Method: DELETE
- Path: `/jobs/{jobId}`
- Headers: `X-API-Key: <SERVER_API_KEY>`
- Expected status code: 204
- Expected response: empty body

### Get deleted job (should 404)
- Method: GET
- Path: `/jobs/{jobId}` (same jobId, after DELETE)
- Headers: `X-API-Key: <SERVER_API_KEY>`
- Expected status code: 404
- Expected response field: `{"error": "Job not found or expired"}`

### Unknown route
- Method: GET
- Path: `/nonexistent`
- Expected status code: 404

---

## Known Inputs for Testing

### Minimal valid zip (for upload tests)
Generate in Python:
```python
import io, zipfile, base64

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as zf:
    zf.writestr("hello.txt", "world")
MINIMAL_ZIP_B64 = base64.b64encode(buf.getvalue()).decode()
```

### Known `normalize_plan_relative` inputs
- `"./migrated/main.py"` → `"migrated/main.py"`
- `"migrated/main.py"` → `"migrated/main.py"`
- `"  ./src/foo.py  "` → `"src/foo.py"`

### Known `extract_github_url` inputs
- `"migrate https://github.com/acme/repo to Python"` → `"https://github.com/acme/repo"`
- `"no url here"` → `None`
- `"https://gitlab.com/acme/repo"` → `None`

### Known `summarise_test_errors` inputs
- `"2 failed, 3 passed in 1.2s"` → `"2 failed, 3 passed in 1.2s"`
- `"Tests: 1 failed, 2 passed"` → `"Tests: 1 failed, 2 passed"`
- `""` → `"Tests failed — see output for details"`

### Known `parse_owner_repo` inputs
- `"https://github.com/acme/my-repo"` → `{"owner": "acme", "repo": "my-repo"}`
- `"git@github.com:acme/my-repo.git"` → `{"owner": "acme", "repo": "my-repo"}`
- `"https://gitlab.com/acme/repo"` → `None`
