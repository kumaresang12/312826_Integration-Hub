# Mock Build & Test Endpoints — Contract

Two SSE endpoints that return canned success/failure responses with no real Docker, compilation, or test runner involved. Use these to wire the four-stage pipeline (plan → code → build → test) end-to-end without paying the cost of a real build/test.

**Common rules**
- `Authorization`: every request must include `X-API-Key: <SERVER_API_KEY>` header → `401` otherwise
- `Content-Type: application/json` request body
- Response: `Content-Type: text/event-stream` (use `curl -N` to disable buffering)
- Each event: `data: <json>\n\n`
- Stream ends with one terminal `result` event followed by `stream_end`

---

## 1. `POST /build/mock`

Returns a fake "build succeeded" response without invoking any build tool.

### Request body

```json
{
  "plan": { "...": "MigrationPlan returned by /plan" },
  "files": { "migrated/app.py": "..." },
  "delayMs": 0
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `plan` | `MigrationPlan` | yes | Used only to echo `buildCommand` / `runCommand` |
| `files` | `Record<string,string>` | no | Ignored — accepted for API symmetry with `/code` |
| `delayMs` | int | no, default `0`, max `10000` | Artificial delay before responding, lets clients exercise streaming UIs |

### SSE events

| `type` | Payload | When |
|---|---|---|
| `status` | `{ type, content: "Brewing with Docker… (mock)" }` | once at start |
| `build_output` | `{ type, content: "[mock] $ <buildCommand>\n[mock] Build succeeded.\n" }` | once |
| `result` | see below | terminal |
| `stream_end` | `{ type }` | last |

### Terminal `result`

```json
{
  "type": "result",
  "status": "success",
  "succeeded": true,
  "mock": true,
  "deployedUrl": "http://localhost:8080",
  "buildCommand": "<plan.buildCommand>",
  "runCommand": "<plan.runCommand>",
  "logs": "[mock] Build succeeded in 0.0s\n",
  "logFile": {
    "path": "migrated/logs/build.md",
    "content": "# Build Log (mock)\n\n- **Status:** success\n- **Build command:** `<cmd>`\n..."
  }
}
```

`mock: true` is always present so callers can distinguish mock from real responses. `deployedUrl` is hard-coded to `http://localhost:8080`. `logFile.content` is a markdown report the caller should write to disk alongside the generated source files (default path `migrated/logs/build.md`).

### Pre-stream errors

```
HTTP 400 — { "error": "Missing required field: plan" }
HTTP 401 — { "error": "Unauthorized: provide your API key in the X-API-Key header" }
```

### Example

```bash
curl -sN -X POST http://server:8000/build/mock \
  -H "X-API-Key: $KEY" \
  -H "Content-Type: application/json" \
  -d '{"plan":{"sourceLanguage":"python","targetLanguage":"python","deployMode":"none","buildCommand":"docker build -t app .","runCommand":"docker run app","files":[],"steps":[]}}'
```

---

## 2. `POST /test/mock`

Returns a fake test-run response (3 tests, all pass by default; pass `fail: true` to fail one).

### Request body

```json
{
  "plan": { "...": "MigrationPlan" },
  "files": { "...": "..." },
  "delayMs": 0,
  "fail": false
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `plan` | `MigrationPlan` | yes | Echoed into the response |
| `files` | `Record<string,string>` | no | Ignored |
| `delayMs` | int | no, default `0`, max `10000` | Artificial delay |
| `fail` | bool | no, default `false` | If `true`, returns a fake failure result so callers can exercise their error path |

### SSE events

| `type` | Payload | When |
|---|---|---|
| `status` | `{ type, content: "Deliberating on the deployed system… (mock)" }` | once |
| `test_result` | `{ type, content: "[mock] 3/3 tests passed" }` (or `2/3` if `fail`) | once |
| `result` | see below | terminal |
| `stream_end` | `{ type }` | last |

### Terminal `result` — success (default)

```json
{
  "type": "result",
  "status": "success",
  "passed": true,
  "mock": true,
  "summary": "[mock] All 3 tests passed.",
  "tests": [
    { "name": "GET /healthz returns 200",    "status": "pass" },
    { "name": "POST /items creates an item", "status": "pass" },
    { "name": "GET /items lists items",      "status": "pass" }
  ],
  "logFile": {
    "path": "migrated/logs/test.md",
    "content": "# Test Log (mock)\n\n- **Status:** success\n- **Passed:** 3/3\n..."
  }
}
```

### Terminal `result` — failure (`fail: true`)

```json
{
  "type": "result",
  "status": "failure",
  "passed": false,
  "mock": true,
  "summary": "[mock] 1/3 tests failed.",
  "tests": [
    { "name": "GET /healthz returns 200",    "status": "pass" },
    { "name": "POST /items creates an item", "status": "fail",
      "error": "[mock] expected 201, got 500" },
    { "name": "GET /items lists items",      "status": "pass" }
  ],
  "logFile": {
    "path": "migrated/logs/test.md",
    "content": "# Test Log (mock)\n\n- **Status:** failure\n- **Passed:** 2/3\n..."
  }
}
```

### Pre-stream errors

```
HTTP 400 — { "error": "Missing required field: plan" }
HTTP 401 — { "error": "Unauthorized: provide your API key in the X-API-Key header" }
```

### Example

```bash
# success
curl -sN -X POST http://server:8000/test/mock \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"plan":{"sourceLanguage":"python","targetLanguage":"python","deployMode":"none","files":[],"steps":[]}}'

# failure path
curl -sN -X POST http://server:8000/test/mock \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"plan":{"sourceLanguage":"python","targetLanguage":"python","deployMode":"none","files":[],"steps":[]},"fail":true}'
```

---

## 3. Caller obligations for `logFile`

Both endpoints return a `logFile: { path, content }` object in the terminal `result`. The caller is expected to write `content` to disk at `path` (relative to the migration output root) **alongside** the generated source files from `/code`. The default paths are:

- `migrated/logs/build.md`
- `migrated/logs/test.md`

If your client already has its own logging, you may ignore `logFile` — but the field will always be present.

---

## 4. Verification checklist

1. `POST /build/mock` with a valid `plan` → `result.mock === true`, `succeeded === true`, `deployedUrl === "http://localhost:8080"`, `logFile.content` is non-empty markdown.
2. `POST /test/mock` with a valid `plan` → `result.mock === true`, `passed === true`, `tests.length === 3`, all `pass`.
3. `POST /test/mock` with `fail: true` → `result.passed === false`, exactly one entry in `tests` has `status: "fail"`.
4. Either endpoint without `plan` → HTTP 400.
5. Either endpoint without `X-API-Key` → HTTP 401.
6. Either endpoint with `delayMs: 2000` → first SSE event arrives immediately, `result` event arrives ~2s later.
