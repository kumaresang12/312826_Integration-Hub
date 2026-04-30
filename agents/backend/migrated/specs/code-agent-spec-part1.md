# Code Generation Spec (Part 1 of 2)

## Dependency Map

```
src/server.ts
  → imports Orchestrator                from src/orchestrator.ts
  → imports runPlanningAgent            from src/agents/PlanningAgent.ts
  → imports runCodingAgentForFile       from src/agents/CodingAgent.ts
  → imports runBuilderAgent             from src/agents/BuilderAgent.ts
  → imports runTestingAgent             from src/agents/TestingAgent.ts
  → imports runConversationAgent,
            classifyIntent              from src/agents/ConversationAgent.ts
  → imports MigrationPlan, MigrationFile,
            StoredJob, JobResult,
            SendUpdate                  from src/types.ts

src/orchestrator.ts
  → imports runPlanningAgent            from src/agents/PlanningAgent.ts
  → imports runCodingAgentForFile       from src/agents/CodingAgent.ts
  → imports runBuilderAgent             from src/agents/BuilderAgent.ts
  → imports runTestingAgent             from src/agents/TestingAgent.ts
  → imports classifyIntent,
            runConversationAgent,
            extractGitHubUrl,
            cloneGitHubRepo             from src/agents/ConversationAgent.ts
  → imports MigrationPlan, MigrationFile,
            GeneratedFile, SendUpdate   from src/types.ts

src/agents/PlanningAgent.ts
  → imports TOOL_DEFINITIONS,
            executeTool, VirtualFS,
            createVirtualFS             from src/agents/tools.ts
  → imports createAnthropicClient       from src/agents/anthropicClient.ts
  → imports MigrationPlan, SendUpdate   from src/types.ts
  → reads skill files at runtime:
      agents/skills/planning.md
      agents/skills/greenfield-planning.md
      agents/skills/brownfield-planning.md
      agents/skills/languages/cobol.md
      agents/skills/languages/java.md
      agents/skills/languages/python.md

src/agents/CodingAgent.ts
  → imports TOOL_DEFINITIONS,
            executeTool, VirtualFS,
            createVirtualFS             from src/agents/tools.ts
  → imports createAnthropicClient       from src/agents/anthropicClient.ts
  → imports MigrationPlan, MigrationFile,
            GeneratedFile, SendUpdate   from src/types.ts
  → reads skill files at runtime:
      agents/skills/coding.md
      agents/skills/database.md
      agents/skills/languages/cobol.md
      agents/skills/languages/java.md
      agents/skills/languages/python.md

src/agents/BuilderAgent.ts
  → imports TOOL_DEFINITIONS,
            executeTool                 from src/agents/tools.ts
  → imports createAnthropicClient       from src/agents/anthropicClient.ts
  → imports MigrationPlan, SendUpdate,
            ToolCall                    from src/types.ts
  → reads skill file at runtime:
      agents/skills/building.md

src/agents/TestingAgent.ts
  → imports TOOL_DEFINITIONS,
            executeTool                 from src/agents/tools.ts
  → imports createAnthropicClient       from src/agents/anthropicClient.ts
  → imports MigrationPlan, TestResult,
            SendUpdate, ToolCall        from src/types.ts
  → reads skill file at runtime:
      agents/skills/testing.md

src/agents/ConversationAgent.ts
  → imports TOOL_DEFINITIONS,
            executeTool                 from src/agents/tools.ts
  → imports createAnthropicClient       from src/agents/anthropicClient.ts
  → imports SendUpdate                  from src/types.ts

src/agents/tools.ts
  → imports ToolDefinition, ToolCall    from src/types.ts
  (no other internal imports — leaf node)

src/agents/anthropicClient.ts
  → imports Anthropic                   from @anthropic-ai/sdk
  (no other internal imports — leaf node)

src/types.ts
  (no imports — root type definitions)
```

## Conversion Order

1. `src/types.ts` → `migrated/types.py` — Pure type definitions; no dependencies. All other modules import from here.
2. `src/agents/anthropicClient.ts` → `migrated/agents/anthropic_client.py` — Leaf node; only depends on `anthropic` SDK and `python-dotenv`. Must exist before any agent.
3. `src/agents/tools.ts` → `migrated/agents/tools.py` — Leaf node; only depends on `types.py`. All agents import `TOOL_DEFINITIONS` and `executeTool` from here.
4. `src/agents/PlanningAgent.ts` → `migrated/agents/planning_agent.py` — Depends on tools, anthropic_client, types.
5. `src/agents/CodingAgent.ts` → `migrated/agents/coding_agent.py` — Depends on tools, anthropic_client, types.
6. `src/agents/BuilderAgent.ts` → `migrated/agents/builder_agent.py` — Depends on tools, anthropic_client, types.
7. `src/agents/TestingAgent.ts` → `migrated/agents/testing_agent.py` — Depends on tools, anthropic_client, types.
8. `src/agents/ConversationAgent.ts` → `migrated/agents/conversation_agent.py` — Depends on tools, anthropic_client, types.
9. `src/orchestrator.ts` → `migrated/orchestrator.py` — Depends on all five agents and types.
10. `src/server.ts` → `migrated/main.py` — Entry point; depends on orchestrator and all agents. Convert last.
11. Skill `.md` files → `migrated/agents/skills/` — Copy verbatim (action: copy). Must be present before server starts.
12. `(new)` → `migrated/requirements.txt` — Generate from verified PyPI packages after all source files are converted.

## API Contracts

### `GET /health` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none
- Response fields:
  ```json
  {
    "status": "ok",
    "extension": "construct-migrator",
    "version": "0.0.1",
    "timestamp": "ISO-8601 string",
    "auth": "required | disabled (dev mode)"
  }
  ```
- Auth required: No
- Consumed by: health-check probes, CI/CD pipelines

### `POST /upload` (defined in `src/server.ts` → `migrated/main.py`)
- Request body (JSON): `{"zip": "<base64-encoded zip content>"}` OR raw binary body (`Content-Type: application/zip`)
- Response fields:
  ```json
  { "uploadId": "uuid-string", "fileCount": 42 }
  ```
- Auth required: Yes (`X-API-Key` header)
- Consumed by: clients that want to submit a zip before calling `POST /jobs`

### `POST /jobs` (defined in `src/server.ts` → `migrated/main.py`)
- Request body:
  ```json
  {
    "prompt": "string (required)",
    "task_type": "greenfield | brownfield | null",
    "source_code": {
      "github_url": "string (optional)",
      "zip_path": "uploadId or server path (optional)",
      "workspace_path": "string (optional)"
    },
    "spec_doc": "url or path (optional)",
    "supporting_docs": ["url or path"],
    "files": {"relPath": "content"},
    "githubToken": "string (optional)"
  }
  ```
- Response fields (202 Accepted):
  ```json
  {
    "jobId": "uuid-string",
    "streamUrl": "/jobs/{jobId}/stream",
    "filesUrl": "/jobs/{jobId}/files"
  }
  ```
- Auth required: Yes
- Consumed by: orchestration clients that poll or stream job progress

### `GET /jobs/{jobId}/stream` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none; optional query param `?cursor=N` (integer, replay from event N)
- Response: `text/event-stream` (SSE). Each event:
  ```
  id: <seq>
  event: <type>
  data: {"type": "<type>", "content": "...", "data": {...}}
  ```
  Event types emitted: `token`, `status`, `thinking`, `plan`, `file_synced`, `test_result`, `build_output`, `error`, `done`, `result`, `cancelled`, `awaitApproval`, `awaitFileReview`, `awaitForkChoice`
- Final `result` event payload:
  ```json
  {
    "type": "result",
    "data": {
      "status": "success | failure",
      "deployed_url": "string | null",
      "repository_path": "string | null",
      "summary": "string | null",
      "error": "string | null"
    }
  }
  ```
- Auth required: Yes
- Consumed by: frontend / CLI clients streaming job progress

### `GET /jobs/{jobId}` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none
- Response fields:
  ```json
  {
    "jobId": "uuid-string",
    "status": "running | done | error | cancelled",
    "createdAt": "ISO-8601 string",
    "expiresAt": "ISO-8601 string",
    "fileCount": 5,
    "result": { "status": "...", "deployed_url": null, "repository_path": null, "summary": null, "error": null }
  }
  ```
- Auth required: Yes

### `GET /jobs/{jobId}/files` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none
- Response fields (array):
  ```json
  [{ "path": "migrated/main.py", "size": 1234 }]
  ```
- Auth required: Yes

### `GET /jobs/{jobId}/files/{filePath}` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none
- Response: `text/plain; charset=utf-8` — raw file content
- Auth required: Yes

### `DELETE /jobs/{jobId}` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: none
- Response: 204 No Content
- Auth required: Yes

### `POST /migrate` (legacy SSE endpoint, defined in `src/server.ts` → `migrated/main.py`)
- Request body: same shape as `POST /jobs` body (minus `task_type` field)
- Response: `text/event-stream`. Intermediate events: `thinking`, `status`, `error`, `plan`, `test_result`, `build_output`, `file_generated`.
- Final `result` event payload:
  ```json
  {
    "type": "result",
    "status": "success | failure",
    "files": {"targetPath": "fileContent"},
    "summary": "string | null",
    "error": "string | null"
  }
  ```
- Auth required: Yes

### `POST /plan` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: `{"prompt": "string", "workspacePath": "string (optional)", "files": {"path": "content"}}`
- Response: SSE stream. Final `result` event:
  ```json
  { "type": "result", "data": { "plan": { ...MigrationPlan }, "markdown": "string", "specFiles": {"path": "content"} } }
  ```
- Auth required: Yes

### `POST /chat` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: `{"prompt": "string", "workspacePath": "string (optional)"}`
- Response: SSE stream. Final `result` event:
  ```json
  { "type": "result", "data": { "intent": "migration | conversation", "reply": "string (if conversation)" } }
  ```
- Auth required: Yes

### `POST /convert` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: `{"plan": { ...MigrationPlan }, "file": { ...MigrationFile }, "workspacePath": "string", "files": {"path": "content"}}`
- Response: SSE stream. Final `result` event: `{ "type": "result", "data": { "targetPath": "...", "code": "..." } }`
- Auth required: Yes

### `POST /build` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: `{"plan": { ...MigrationPlan }, "workspacePath": "string"}`
- Response: SSE stream. Final `result` event: `{ "type": "result", "data": { "succeeded": true } }`
- Auth required: Yes

### `POST /test` (defined in `src/server.ts` → `migrated/main.py`)
- Request body: `{"plan": { ...MigrationPlan }, "workspacePath": "string"}`
- Response: SSE stream. Final `result` event: `{ "type": "result", "data": { "passed": bool, "errors": "string" } }`
- Auth required: Yes

## Data File Quirks

No JSON/CSV data files are loaded by the application at runtime. The only data files are the skill markdown files in `src/agents/skills/`, which are read as plain text strings and injected into Claude system prompts. These must be copied verbatim — no parsing, no type quirks.

All values are uniform: each skill file is a single `str` read with `open(path).read()`.
