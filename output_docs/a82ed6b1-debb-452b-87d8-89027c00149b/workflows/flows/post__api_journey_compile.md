# Sequence flow — `POST` `/api/journey/compile`

_Source: `spikes/HUB-002/rest-api/server.py:45` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::compile_journey`_

8 rendered call-graph hop(s) from `compile_journey` (flow has 24 raw step(s) at depths up to 2; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → fn: compile_journey → Module: spikes → fn: create_journey → fn: CompileResponse → fn: validate_manifest_strict → fn: CompilationError → fn: load_and_parse_manifest

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_compile_journey as fn: compile_journey
    participant Module_spikes as Module: spikes
    participant fn_create_journey as fn: create_journey
    participant fn_CompileResponse as fn: CompileResponse
    participant fn_validate_manifest_strict as fn: validate_manifest_strict
    participant fn_CompilationError as fn: CompilationError
    participant fn_load_and_parse_manifest as fn: load_and_parse_manifest

    Client->>API: POST /api/journey/compile
    fn_compile_journey->>Module_spikes: definition() (?)
    fn_compile_journey->>fn_create_journey: create_journey()
    fn_compile_journey->>fn_CompileResponse: CompileResponse()
    fn_compile_journey->>fn_validate_manifest_strict: validate_manifest_strict()
    fn_compile_journey->>fn_CompilationError: CompilationError()
    fn_compile_journey->>fn_load_and_parse_manifest: load_and_parse_manifest()
    fn_compile_journey->>fn_CompilationError: CompilationError()
    fn_compile_journey->>fn_CompilationError: CompilationError()
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 1.0, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `post` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:45` |
| 2 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:46` |
| 3 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `definition` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:54` |
| 4 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `src/execution_service/routers/journeys.py::create_journey` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:55` |
| 5 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `spikes/HUB-002/mcp-server/schemas.py::CompileResponse` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:57` |
| 6 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `HTTPException` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:64` |
| 7 | 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `HTTPException` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:66` |
| 8 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:284` |
| 9 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/validator.py::validate_manifest_strict` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:302` |
| 10 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:304` |
| 11 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/loader.py::load_and_parse_manifest` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:308` |
| 12 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:310` |
| 13 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_unique_step_ids` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:313` |
| 14 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_step_references` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:314` |
| 15 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_entry_step` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:315` |
| 16 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_loop_constraints` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:316` |
| 17 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_human_step_constraints` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:317` |
| 18 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:321` |
| 19 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::determine_entry_step` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:325` |
| 20 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:327` |
| 21 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_unreachable_steps` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:330` |
| 22 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::build_edges` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:337` |
| 23 | 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/models.py::CompiledJourney` | `spikes` | yes | 0.85 | `spikes/HUB-003/compiler/compiler.py:339` |
| 24 | 2 | `src/execution_service/routers/journeys.py::create_journey` | `src/execution_service/routers/journeys.py::create_journey` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:60` |

---

See also: [API reference](../../api-reference/routes/post__api_journey_compile.md) — request / response schema, parameters, and OpenAPI fragment.
