# Developer Code Drilldown: Integration Hub v3 (feat/RIAI-0000-integration-hub-v3)

This document traces the full request flow from the FastAPI entry point through scope classification, journey building, context retrieval (Method1 / Enterprise Memory), plan validation, agent matching, and in-memory execution — with concrete examples (SAP S/4HANA) and sample request/response JSON.

Coverage is limited to **S0, S1, and S2** scope buckets. S3 (code generation) is out of scope for this drilldown.

---

## Overview

```
Entry point: start_server.py → src/reinvention_ai_integration_hub/app.py
Chat router: src/reinvention_ai_integration_hub/routers/chat.py
Journey orchestration: src/reinvention_ai_integration_hub/services/journey_builder_service.py
Scope routing loop: src/reinvention_ai_integration_hub/services/scope_router.py
Scoping state: src/reinvention_ai_integration_hub/services/scoping_session.py
M1 context prep: src/reinvention_ai_integration_hub/services/m1_planning_handler.py
Context builder & Method1: src/reinvention_ai_integration_hub/services/context_builder_service.py
Plan streaming & matching: src/reinvention_ai_integration_hub/services/planning_stream_handler.py
Plan parsing / agent matching: src/reinvention_ai_integration_hub/services/workflow_plan_parser.py
Planning state machine: src/reinvention_ai_integration_hub/services/planning_service.py
In-memory executor: src/reinvention_ai_integration_hub/executor/execution_orchestrator.py
Step executor: src/reinvention_ai_integration_hub/executor/step_executor.py
Activity (execution unit): src/reinvention_ai_integration_hub/executor/activity.py
Ask Mode: handled inline in journey_builder_service.py (ask_mode branch)
Ask session: src/reinvention_ai_integration_hub/services/ask_session.py
```

---

## 1. Entry point — `start_server.py` → `app.py`

`start_server.py` loads `.env` with `override=True` (ensuring environment always takes precedence over shell), optionally warns when `EXECUTOR_BACKEND=temporal` but Temporal is unreachable, and launches uvicorn on `APP_PORT` (default `8002`).

```python
uvicorn.run(
    "reinvention_ai_integration_hub.app:app",
    host=host, port=port,
    reload=True, reload_dirs=[src_path]
)
```

`app.py` builds the FastAPI application, wires CORS, mounts the five routers (`health`, `chat`, `evaluation`, `models`, `execute`), and runs `TemporalBootstrapper.bootstrap()` at startup. When `EXECUTOR_BACKEND=local` (the default) the bootstrapper is a no-op and Temporal is never connected — all execution runs in-process.

**Routers registered:**

| Router | Prefix | Purpose |
|--------|--------|---------|
| `health` | `/health` | Liveness & readiness check |
| `chat` | `/v1/chat` | Streaming and non-streaming chat completions |
| `evaluation` | `/v1/evaluate` | Journey evaluation scoring |
| `models` | `/v1/models` | Available model listing |
| `execute` | `/v1/execute` | Direct execution of an already-approved workflow |

---

## 2. Chat router (`routers/chat.py`)

Both `POST /v1/chat/completions` (non-streaming) and `POST /v1/chat/completions/stream` share the same pre-processing block:

1. **Scope token gate** — verifies `X-Scope-Token` (an ASL-signed JWT) when present. Extracts `client_id`, `client_name`, and `allowed_context_sources`. Builds a `client_context` system message that names the consultant, the client engagement, and the allowed EM sources, then prepends it to `request.messages`.
2. **Delegate to `JourneyBuilderService`** — the router passes `tenant_id` (from `tenant-id` header), `subject_token` (Keycloak JWT), `transaction_id`, and `product_caller` downstream.

The streaming endpoint returns a `StreamingResponse(media_type="text/event-stream")` wrapping the `chat_completion_stream` async generator.

---

## 3. JourneyBuilderService — top-level dispatch (`chat_completion_stream`)

`JourneyBuilderService` is instantiated once at module load and shared across all chat requests. Its `chat_completion_stream` is the central async generator that drives every turn.

### 3.1 Per-turn pre-processing (all paths)

Before branching, every streaming turn runs:

1. **HITL Temporal intercept** — if `EXECUTOR_BACKEND=temporal` and `self._active_temporal_workflows[tenant_id]` is set, the message is classified for step decision intent. A matching "approve/skip/reject step" reply is sent as a Temporal signal and the turn returns immediately without entering the planning pipeline.
2. **File attachment injection** — `_inject_file_attachment(request)` is called. If `file_attachment.s3_key` is present, boto3 fetches the file from S3 and inserts it as the first system message. The inline `content` field is the fallback when S3 is unavailable. An `[FILE_UPLOAD_NO_EXPLICIT_INTENT]` sentinel is added when no user text accompanied the file, prompting the LLM to ask what the user wants to do. The `file_attachment` field is cleared before the request reaches LiteLLM (providers reject unknown fields).

### 3.2 Ask Mode branch (early exit)

Triggered when `request.ask_mode=True`. This branch completely bypasses the planning pipeline. Detailed in section **6** below.

### 3.3 Governed Planning Shell (Cluster 4 Stage A)

All non-Ask Mode requests enter the planning shell (effectively unconditional since `planning_mode` defaults to `True`). The shell manages a lifecycle of short-circuit paths before falling through to the main LLM streaming call:

| Path | Trigger | Action |
|------|---------|--------|
| PPT response | Last user message is "0" / "yes, generate ppt" | Emit `ppt_generated` event, return |
| Explore-journey response | Last user message is "0" / "yes, start new journey" | Clear all workflow state + scoping session, return |
| Agent override / clear | Message contains `use_alternate_agent` or `clear_step_agent` JSON | Mutate workflow execution payload, emit `execution_payload_ready`, return |
| Approval intent | Workflow is THINKING with a plan AND user expresses approval | Transition to APPROVED, emit `planning_approved` + `execution_payload_ready`, fall through to executor |
| Modify / refinement intent | Workflow is THINKING with a plan AND user requests changes | Stay in THINKING, optionally set `_replan_mode=True` for inline edit streaming |
| Restore version intent | User requests a historical plan version | Retrieve snapshot from `_PLAN_VERSIONS_STORE`, emit `execution_payload_ready`, return |
| APPROVED + execute intent | Workflow is APPROVED AND user expresses execute intent | Route to executor (local or Temporal) |

Intent classification (approve/modify/use_version/neither) is done by a **single unified LLM call** (`ConversationIntentDetector.classify_intent`). It reads the last user and last assistant messages and returns a `UnifiedIntentResult`. This replaces what were formerly two separate classifier round-trips.

---

## 4. Scope Routing — S0 → S1 / S2

When no workflow exists for the current conversation the request falls through all short-circuit paths and enters **Gate 3** — the scope routing loop.

### 4.1 Scope buckets

| Bucket | Meaning |
|--------|---------|
| **S0 GENERAL** | Greeting, pleasantry, or completely ambiguous intent — loop continues |
| **S1 OUT_OF_DOMAIN** | Substantive but definitively outside platform scope — session terminates |
| **S2 M1** | Enterprise transformation, modernisation, ERP, cloud migration, AI strategy — hand off to M1 path |

### 4.2 ScopingSession (`services/scoping_session.py`)

A `ScopingSession` is created on the first turn of every conversation, keyed by `(tenant_id, conversation_id)` with a 24-hour TTL. It accumulates:

- `bucket` — current classification (defaults to S0).
- `locked` — set to True once an S2 decision is confirmed by the user.
- `qa_turns` — `(question, answer)` pairs from the scoping Q&A (capped at 20).
- `doc_content` — document text collected during scoping (≤ 8 000 chars).
- `routing_reason` — the LLM's free-text rationale for the scope decision.
- `awaiting_confirmation` — True between first S2 decision emission and user confirmation.

Key mutation methods:
- `lock(S2, routing_reason)` — locks session to S2 and marks it ready for M1 handoff.
- `mark_out_of_domain()` — transitions to S1; prevents re-entry on subsequent turns.
- `build_context_block()` — serialises Q&A as a `[SCOPING CONTEXT]` system block for injection into the first planning turn.
- `enrich_search_query(base_query)` — appends Q&A answers to the base query for EM retrieval, capped at 800 chars.

### 4.3 Scope routing loop (`services/scope_router.py`)

`scope_router.run()` is called by `JourneyBuilderService` on every turn while `scope_session.locked=False`. It:

1. Copies the request, appending the `[SCOPING MODE]` preamble as the **last** system message (overrides the journey builder skill's default "plan-first" behavior).
2. Passes prior Q&A into the preamble so the LLM never re-asks answered questions.
3. Calls `MCPConnector.chat_completion_stream` with the modified request.
4. Streams the LLM response verbatim to the client **after stripping the embedded `scope_decision` JSON block** before it reaches the user.
5. Parses `extract_scope_decision(content)` from the buffered full response.

The LLM follows one of three cases per turn:

- **Case A (confident S2)**: Writes one sentence acknowledging the request → emits `{ "scope_decision": "S2", "routing_reason": "..." }` JSON → done. On the *next* user reply the session is locked.
- **Case B (S1 — out of domain)**: Politely declines → emits S1 decision → session marked `out_of_domain`.
- **Case C (S0 — still ambiguous)**: Asks one clarifying MCQ using `{ "question": "...", "options": [...], "freeTextLabel": "..." }`. The answer is recorded in `session.add_qa(question, answer)`.

Once an S2 decision is detected and the user confirms, `scope_session.lock(S2, routing_reason)` is called and `JourneyBuilderService` creates the workflow via `PlanningService.create_workflow()`.

**Example — SAP S/4HANA (single-turn classification):**

User message (Turn 1):
```
We're implementing SAP S/4HANA as our core ERP system for finance, procurement,
and supply chain.
```

Scope routing LLM output (stripped before display):
```
Got it — it sounds like you want to plan an SAP S/4HANA ERP implementation
covering finance, procurement, and supply chain. Feel free to confirm or share
any additional details.

```json
{
  "scope_decision": "S2",
  "routing_reason": "User explicitly asked for an SAP S/4HANA ERP implementation"
}
```
```

Visible to user (after stripping):
```
Got it — it sounds like you want to plan an SAP S/4HANA ERP implementation
covering finance, procurement, and supply chain. Feel free to confirm or share
any additional details.
```

On the *next* turn (user: "Yes, let's proceed") the session locks to S2, the workflow is created in THINKING state, and the M1 planning pipeline begins.

---

## 5. M1 Planning Path — Turn-by-turn flow

Once the scope session is locked to S2 and a workflow exists, `JourneyBuilderService` delegates to three sub-handlers:

```
M1PlanningHandler.prepare_context()   ← EM retrieval, context injection
PlanningStreamHandler.stream()         ← LLM streaming, plan detection, agent matching
JourneyBuilderService                  ← orchestrates post-stream actions
```

### 5.1 Phase detection (`context_builder_service.detect_journey_phase`)

Called by `M1PlanningHandler` before every planning turn. Decision tree (first match):

1. `replan_mode=True` → `REPLAN`
2. `workflow.plan is None` (no plan produced yet) → `INDICATIVE_JOURNEY`
3. `workflow.plan is not None` → `REFINED_JOURNEY`
4. Last assistant message contains a JSON context-gathering form → `CONTEXT_GATHERING`
5. Default → `CONTEXT_GATHERING`

`REFINED_JOURNEY` is checked **before** context-gathering form detection. This ensures the `[METHOD ONE REFERENCE PLAN]` context is always re-injected on every subsequent turn once a plan exists, preserving the original step structure across refinements.

### 5.2 Scoping context injection (Turn 1 planning turn only)

When the scoping session has accumulated Q&A and `workflow.plan is None`, `M1PlanningHandler` injects `scope_session.build_context_block()` as a system message. This block looks like:

```
[SCOPING CONTEXT — USE THIS TO ENRICH PLAN DESCRIPTIONS]
The following clarifying questions were answered by the user before the plan
was generated. Use these answers to tailor step descriptions and recommendations
to the user's specific context. Do NOT use them to change the plan structure,
phases, or step names — those are authoritative from Method1.

Q1: What is the primary business driver for this implementation?
A1: Consolidating 5 legacy ERP systems into a single platform.
Q2: What is the deployment timeline?
A2: 18-month phased rollout starting Q3 2025.
[END SCOPING CONTEXT]
```

Separately, `scope_session.enrich_search_query(routing_reason)` builds an enriched EM search query by appending Q&A answers to the routing reason. This richer query is injected as a temporary user message before EM retrieval and removed immediately afterwards.

### 5.3 Enterprise Memory retrieval — Method1 (`context_builder_service.py`)

`ContextBuilderService.build_context_with_metadata()` runs retrieval for `INDICATIVE_JOURNEY` and `REFINED_JOURNEY` phases (configured in `config/context_builder_config.json`).

**Context sources configured:**

| Source | Phase(s) | Notes |
|--------|----------|-------|
| `method1` (EM, method_one_retrieval=true) | indicative_journey, refined_journey | Primary Method1 SA plan retrieval |
| `method1_ask` (EM, method_one_retrieval=true) | ask_mode only | Separate ask-mode source |
| `client_collection` (EM) | refined_journey | Disabled by default |

For the M1 planning path, only EM-backed sources are used (`s.enterprise_memory is not None`). Static sources (e.g. GenWizardProxy) are excluded. This ensures that when EM is unreachable, the failure is surfaced explicitly rather than silently using a static fallback.

**Retrieval steps:**

1. `_build_search_query(messages)` — extracts the latest user message as the EM search query for INDICATIVE_JOURNEY (dropping earlier turns that may be generic/greeting). For REFINED_JOURNEY, the full conversation summary is used.
2. Token exchange — `_exchange_token(subject_token, sources)` performs Keycloak OBO exchange when sources require auth.
3. `_retrieve_priority()` — POSTs to `${DOCUMENT_API_BASE_URL}/v1/retrieval` for each source in priority order, stopping at the first source that returns results.

**EM POST payload (Method1, SAP S/4HANA example):**

```json
{
  "search_query": "SAP S/4HANA ERP implementation covering finance, procurement, and supply chain. Consolidating 5 legacy ERP systems. 18-month phased rollout.",
  "chunk_limit": 10,
  "filter_criteria": { "similarity_percentage": 50 },
  "classification_context": "method1",
  "language": "en",
  "method_one_retrieval": true
}
```

**EM sample response (trimmed):**

```json
{
  "chunks": [
    { "chunk_id": "c1", "chunk_text": "Method One: SA templates for ERP migrations..." }
  ],
  "total_results": 3,
  "llm_response": "SELECTED_SA: 'SAP_ERP_MIGRATION_STANDARD'; NOTES: 'Phased rollout: core finance -> procurement -> supply chain.'",
  "selected_sa": "SAP_ERP_MIGRATION_STANDARD",
  "sa_plan": [
    { "step": 1, "title": "Discovery & requirements", "description": "Map current processes to S/4HANA", "phase": "Phase 1: Discovery" },
    { "step": 2, "title": "Data migration and master data design", "description": "Design mapping and cleansing", "phase": "Phase 2: Data" },
    { "step": 3, "title": "Integration & testing", "description": "Build interfaces for procurement and supply chain", "phase": "Phase 3: Integration" },
    { "step": 4, "title": "Pilot and cutover", "description": "Run pilot, validate controls, cutover", "phase": "Phase 4: Cutover" },
    { "step": 5, "title": "Post-go-live support", "description": "Stabilize and optimize", "phase": "Phase 5: Stabilization" }
  ]
}
```

### 5.4 EM signal detection and injection

After retrieval, `M1PlanningHandler` checks for failure signals on `INDICATIVE_JOURNEY`:

| Signal | Condition | Injected text |
|--------|-----------|---------------|
| `[EM_UNAVAILABLE]` | EM API was unreachable (`em_unreachable`) | Injects sentinel; skill falls back to model knowledge |
| `[EM_NO_MATCH]` | EM returned no results or Method1 returned no `sa_plan` | Injects sentinel; LLM asked to generate a journey without M1 template |

On success, `DocumentProcessor.inject_journey_context(request, formatted_context)` injects the formatted EM context as a system message. The `formatted_context` produced by `_format_context()` is a structured block beginning with `[ENTERPRISE MEMORY CONTEXT]` containing the LLM-ready SA plan and chunk summaries.

**`ContextBuildResult` returned by `build_context_with_metadata` (S/4HANA example):**

```json
{
  "formatted_context": "[ENTERPRISE MEMORY CONTEXT]\n[METHOD ONE REFERENCE PLAN]\n...",
  "has_sa_plan": true,
  "selected_sa": "SAP_ERP_MIGRATION_STANDARD",
  "sa_plan": [ /* steps as above */ ],
  "condensed_steps": [ /* brief step array for agent matching */ ],
  "method_one_retrieval": true,
  "source_name": "method1",
  "retrieval_failed": false
}
```

### 5.5 `journey_source` SSE event

`M1PlanningHandler.prepare_context()` emits exactly one SSE event on the normal path (before yielding control to `PlanningStreamHandler`):

```json
{
  "type": "event",
  "eventName": "journey_source",
  "eventStatus": "method1",
  "eventMessage": "SAP ERP Migration Standard",
  "data": {
    "source": "method1",
    "selected_sa": "SAP_ERP_MIGRATION_STANDARD",
    "has_sa_plan": true
  }
}
```

---

## 6. Ask Mode

### 6.1 Activation

Ask Mode is activated when the request carries `ask_mode=True`. It bypasses the planning pipeline entirely and operates as a focused enterprise Q&A.

### 6.2 Skill injection

All existing system messages are stripped from the request and replaced with the `ask_mode.md` skill (loaded via `load_ask_mode_skill()`). Key rules in `skills/ask_mode.md`:
- Answer from enterprise memory context when present; do not fabricate.
- Never emit journey plans, phases, or `EXECUTION_PAYLOAD`.
- When EM retrieval finds nothing, surface a **knowledge gap** — do NOT generate an AI-only answer.
- Multi-turn sessions: use injected step-drill context for follow-up questions.

When `request.client_context` is set (by the scope token gate in the router), it is appended to the ask_mode system prompt **after** skill injection, since the injection strips all prior system messages.

### 6.3 Context source — `method1_ask`

Ask Mode uses `ContextBuilderService.build_ask_mode_context()`, which queries only sources flagged with `askMode: true` in `config/context_builder_config.json`. The only such source is `method1_ask` — a Method1 EM collection identical to `method1` but scoped exclusively to Ask Mode.

**What is NOT included in Ask Mode context:**

- No `client_collection` lookup (disabled globally).
- No project-context parsing or scoping Q&A enrichment.
- No `[METHOD ONE REFERENCE PLAN]` block — the `sa_plan` is formatted directly as structured phases/steps for Q&A.
- No ARC data source (not present in this codebase at all).

**Ask Mode context construction:**

For Method1 results, the context builder structures the `sa_plan` as grouped phases and individual steps:

```
[ASK MODE CONTEXT START]
--- Source: method1_ask (collection: method1) ---
Overview: SELECTED_SA: 'SAP_ERP_MIGRATION_STANDARD'; NOTES: ...

Solution Area: SAP ERP Migration Standard
Phase: Phase 1: Discovery
  - Discovery & requirements
    Description: Map current processes to S/4HANA
    Duration: 4 weeks
Phase: Phase 2: Data
  - Data migration and master data design
    Description: Design mapping and cleansing
...
[ASK MODE CONTEXT END]
```

### 6.4 Confidence gate

`ASK_MODE_MIN_SIMILARITY` env var (default `50`%) is checked:

- `search_attempted=True` AND no hits at all → **knowledge gap** — emit `ask_mode_knowledge_gap` event with `fallback_allowed=false`, return hard gap message. No LLM call is made.
- `search_attempted=True` AND hits below threshold → low-confidence context injected but the LLM still answers; a warning is logged.
- `search_attempted=False` (greeting / very short message) → `_is_pure_conversational_message()` suppressed retrieval; the LLM answers from skill instructions only.

### 6.5 `ask_mode_context` SSE event

Emitted before the LLM stream begins:

```json
{
  "type": "event",
  "eventName": "ask_mode_context",
  "data": {
    "answer_source": "enterprise_memory",
    "search_attempted": true,
    "sources": ["method1_ask"],
    "avg_similarity": 74.3,
    "max_similarity": 88.1,
    "total_chunks": 8
  }
}
```

### 6.6 AskSession — multi-turn context (`services/ask_session.py`)

Each Ask turn is persisted in an `AskSession` keyed by `(tenant_id, chat_id or conversation_id)` with a 24-hour TTL and a maximum of **3 turns** (oldest evicted). Each `AskTurn` stores:

- `user_prompt` (first 300 chars)
- `selected_sa` from Method1
- `sa_plan_map` — `{step_name_lower: step_dict}` for fast follow-up drilling
- `retrieved_chunks` (up to 20)

On follow-up turns, `AskSession.find_step_context(user_message)` checks whether the user's question references a known step name from prior turns. If matched, the step's full detail (description, deliverables, duration) is injected as additional context, enabling deep step-level drilling without a fresh EM retrieval for every follow-up.

`AskSession.merge_and_weight_query(new_question)` builds a composite EM query from the new question + prior SA names, capped at 800 chars.

### 6.7 Ask Mode flow summary

```
ask_mode=True
  → strip system messages, inject ask_mode.md skill
  → check AskSession for prior turns
  → ContextBuilderService.build_ask_mode_context() → EM (method1_ask)
  → confidence gate: no hits → knowledge_gap (hard stop, no LLM)
  → inject formatted context into request
  → inject step-drill context from AskSession if applicable
  → MCPConnector.chat_completion_stream (include_mcp_tools=False)
  → StreamResponseBuilder formats chunks
  → AskSession.add_turn() persists turn artifacts
  → stream_end event → [DONE]
```

---

## 7. Plan Streaming Handler (`services/planning_stream_handler.py`)

`PlanningStreamHandler.stream()` is called by `JourneyBuilderService` for every M1 planning turn after `M1PlanningHandler.prepare_context()` completes.

### 7.1 MCP tools decision

MCP tools are **disabled** when:
- Method1 returned a pre-synthesised `sa_plan` (`context_result.method_one_retrieval and context_result.has_sa_plan`). The LLM must transcribe the M1 plan faithfully, not invoke tools.
- `_replan_mode=True` (inline modification turn). The LLM only needs conversation history to revise the JSON.

MCP tools are **enabled** on first-turn conversational scoping (no M1 plan yet) and on generic clarification turns.

### 7.2 LLM stream buffering and thinking summarizer

`MCPConnector.chat_completion_stream(request)` streams raw SSE chunks from LiteLLM. `StreamResponseBuilder` intercepts each chunk:

- `reasoning_content` (extended thinking) chunks are buffered in `raw_thinking_buffer`. When the thinking block ends, `stream_summarize_thinking()` calls a second LLM pass to compress the raw reasoning into a human-readable summary that is emitted as `reasoning_content` SSE events.
- `content` chunks are buffered through `buffer_content_event()` which manages paragraph-level buffering for smooth UI rendering.
- Activity log entries (`EventBus`) are drained and appended to the thinking summary so the user sees a narrative of what the backend retrieved and did.

### 7.3 Post-stream plan detection and state transitions

After the full LLM response is buffered, `PlanningStreamHandler` runs detection in sequence:

1. **Context-gathering form detection** — checks for `{ "question": ..., "options": [...] }` JSON in the content. If detected, no plan workflow action is needed; the LLM is simply asking the user for more info.
2. **Plan JSON extraction** (`WorkflowPlanParser._extract_steps_array_with_strategy`) — tries `json_block` strategy (````json [ ... ]```` fence) then `bare_json` (bare array). On success, the steps array is parsed into a `Plan` Pydantic model.
3. **Plan validation** (`PlanValidator.validate_plan`) — see section **8**.
4. **Agent matching** (`WorkflowPlanParser.run_agent_matching_and_embed`) — see section **9**.
5. **Workflow state update** — `PlanningService.attach_plan_stay_thinking()` attaches the validated `Plan` to the workflow (stays in `THINKING`; Method1 flows skip `PLAN_READY`). The execution payload is stored via `planning_svc.update_execution_payload()`.
6. **`execution_payload_ready` SSE event** — emitted with the workflow_id, plan_version, and full agent matching payload.
7. **Evaluation trigger** (when enabled) — the `EvaluationService` is called asynchronously with the plan content.

---

## 8. Plan Validation (`core/plan_validator.py`)

`PlanValidator.validate_plan(plan_dict)` performs schema and semantic checks:

- **Schema validation** — parses the raw dict into the `Plan` Pydantic model. Schema errors produce a `Plan` with `ERROR`-level `validation_results`; the validator never raises.
- **Dependency IDs** — every `depends_on` step id must exist in the plan. Missing references are recorded as `ERROR`s.
- **Info checks** — missing step descriptions, missing phase/step numbers → `INFO`-level results.
- **Parallelism** — steps with no `depends_on` are marked `is_parallelizable=True`.
- **`has_hard_errors`** — True if any `ERROR`-level results exist. Callers check this before proceeding to agent matching.

---

## 9. Agent Matching and Execution Payload (`services/workflow_plan_parser.py`)

`WorkflowPlanParser.run_agent_matching_and_embed()` runs after plan validation:

1. **Step array construction** — converts the `Plan` model into a `matches`-style payload with fields: `Phase`, `SubPhase`, `Step No.`, `Step Name`, `Description`, `Pre-Requisite`, `isParallelizable`.
2. **SubPhase resolution** — `_populate_subphases_from_narrative()` cross-references the LLM narrative markdown to recover SubPhase names that the LLM may have written in the prose but omitted from the JSON array. `_resolve_subphase_name()` ensures SubPhase never duplicates its parent Phase name.
3. **Agent matching** — `WorkflowMatchingService.get_serialised_matches_from_json_hybrid(step_array, tenant_id)` uses a `SingleShotAgentMatcher` (or hybrid matcher when `AGENT_MATCHING_STRATEGY=hybrid`) to assign `primaryAgent` and `secondaryAgents` for each step.

The output `execution_payload` is the structure used by the executor:

```json
{
  "strategy": "single-shot-llm-matching",
  "model": "<model-name>",
  "workflow_id": "wf-abc123",
  "matches": [
    {
      "phase": "Phase 1: Discovery",
      "stepNumber": "Step: 1",
      "step_name": "Discovery & requirements",
      "step_description": "Map current processes to S/4HANA. Consolidating 5 legacy ERP systems.",
      "skills": ["erp", "sap"],
      "justification": "Matched because ...",
      "isParallelizable": false,
      "primaryAgent": { "agentId": "agent-123", "agentName": "SAP Discovery Specialist" },
      "primaryScore": 0.92,
      "secondaryAgents": [{ "agentId": "agent-456", "score": 0.78 }]
    }
  ]
}
```

The `execution_payload_ready` SSE event carrying this payload is how the UI learns the `workflow_id` and the full agent assignment. It also enables the version history panel:

```json
{
  "type": "event",
  "eventName": "execution_payload_ready",
  "eventStatus": "ready",
  "eventMessage": "Execution payload ready",
  "data": {
    "workflow_id": "wf-abc123",
    "plan_version": 1,
    "plan_version_count": 1,
    "execution_payload": { /* full matches payload above */ }
  }
}
```

---

## 10. Workflow State Machine (`core/workflow_state_machine.py` + `services/planning_service.py`)

`PlanningService` owns the durable workflow store. The `WorkflowStateMachine` enforces valid transitions.

**States and transitions:**

```
THINKING → APPROVED      (user approves)
THINKING → THINKING      (user refines — stays in THINKING)
APPROVED → EXECUTING     (execution started)
APPROVED → THINKING      (revert after partial failure)
EXECUTING → COMPLETE     (all steps succeeded)
EXECUTING → APPROVED     (partial failure — reverts to APPROVED for retry)
COMPLETE  → APPROVED     (rerun requested)
```

`attach_plan_stay_thinking()` attaches a `Plan` without changing state — used when the M1 pre-synthesised plan is available and the user can approve directly from THINKING. There is no intermediate `PLAN_READY` state in this codebase.

**Persistence:** `SQLAlchemyWorkflowRepository` (Postgres via SQLAlchemy) is used when the DB is available. The service falls back to a module-level `_WORKFLOW_STORE` dict for local development. `_PLAN_VERSIONS_STORE` is always in-memory (keyed by workflow_id) to survive DB round-trips that would otherwise lose plan version history.

---

## 11. In-Memory Executor

The default executor (`EXECUTOR_BACKEND=local`) runs entirely within the FastAPI process via asyncio. There is no Temporal dependency.

### 11.1 Architecture

```
JourneyBuilderService
  └─ ExecutionOrchestrator (executor/execution_orchestrator.py)
       └─ PlanNormalizer  (executor/normalizer.py)
       └─ StepExecutor    (executor/step_executor.py)   ← "will become @workflow.defn"
            └─ ExecuteStepActivity  (executor/activity.py)  ← "will become @activity.defn"
```

The code comments throughout the executor explicitly note Temporal migration seams (`# This is what becomes a @workflow.defn when migrating to Temporal`).

### 11.2 `ExecutionOrchestrator.execute_and_stream()`

1. `PlanNormalizer.normalize(matching_payload)` converts the `execution_payload.matches` array into a typed `NormalizedPlan` with `NormalizedStep` objects. Each step carries its `agent_metadata` (embedded at matching time — no runtime registry lookup).
2. An `asyncio.Queue` is created as the event bus between the background executor task and the SSE generator.
3. `StepExecutor.execute(plan, tenant_id, on_step_event)` is launched as a background `asyncio.Task`. It puts `StepEvent` objects into the queue as steps start, complete, or fail.
4. The SSE generator reads from the queue and formats each event via `event_formatter.format_step_event_as_sse()`.
5. A `DONE` sentinel signals queue completion.

### 11.3 `StepExecutor.execute()` — sequential execution loop

Steps are walked sequentially (one at a time). For each step:

1. Resolve the `ResolvedAgent` from `step.agent_metadata` (hydrated at normalisation time).
2. Emit `STEP_STARTED` event.
3. Build `StepContext(previous_results, presigned_data, tenant_config)`.
4. Call `ExecuteStepActivity.execute(context)`.
5. Emit `STEP_COMPLETED` or `STEP_FAILED`.
6. Append result to `previous_results` so later steps can access upstream outputs.

### 11.4 `ExecuteStepActivity.execute()` — three-tier execution

| Tier | Condition | Mechanism |
|------|-----------|-----------|
| **Tier 1: MCP tool** | `step.execution_mode == "tool"` or `toolMetadata` present | `MCPExecutor.execute_tool(tool_name, tool_input)` |
| **Tier 2: Agent HTTP** | `step.agent.runtime.http_config` or A2A endpoint | Direct HTTP POST to the agent's endpoint |
| **Tier 3: LLM fallback** | No direct API, or Tier 1/2 failure | `MCPConnector.chat_completion(request)` via LiteLLM |

No HITL (Human-In-The-Loop) pausing occurs in the standard M1 S2 execution path. The Temporal HITL infrastructure (`hitl_handler.py`) exists in the codebase but is only exercised when `EXECUTOR_BACKEND=temporal`.

### 11.5 SSE event types emitted during execution

| Event | When |
|-------|------|
| `EXECUTION_START` | Before first step |
| `STEP_STARTED` | Each step begins |
| `TOOL_RESULT` | After each MCP tool call completes (streamed in real-time) |
| `STEP_COMPLETED` | Step succeeded with output |
| `STEP_FAILED` | Step failed; execution continues to next steps |
| `EXECUTION_COMPLETE` | All steps finished |

### 11.6 Post-execution

After `StepExecutor.execute()` finishes, `ExecutionOrchestrator` emits `EXECUTION_COMPLETE` with the summary:

```json
{
  "type": "event",
  "eventName": "journey_lifecycle",
  "eventStatus": "journey_run_completed",
  "data": {
    "status": "success",
    "steps_completed": 5,
    "steps_failed": 0,
    "steps_skipped": 0,
    "total_steps": 5
  }
}
```

`JourneyBuilderService` accumulates cumulative `_steps_completed_per_workflow` counts. When `_done >= _total`, the full journey is marked complete. The workflow is transitioned to `COMPLETE` via `PlanningService`. A `stream_lifecycle completed` SSE event is emitted, followed by a PPT offer:

```json
{
  "question": "Would you like me to generate a presentation deck summarising the key outcomes?",
  "options": [
    {"value": "0", "label": "Yes, Generate PPT"},
    {"value": "1", "label": "No, Thank You"}
  ]
}
```

On partial failure, the workflow is reverted to `APPROVED` via `planning_svc.revert_to_approved()`. The user sees a failure summary and can retry by re-expressing execute intent.

---

## 12. Direct Execute endpoint (`routers/execute.py`)

`POST /v1/execute/stream` accepts an `ExecuteRequest(workflow_id, step_selection)` and calls `JourneyBuilderService.execute_workflow_stream()`. This path:

1. Loads the workflow from `PlanningService` — requires `APPROVED` state.
2. Verifies no unmapped steps (`_find_unmapped_steps(matching_payload)`). If any exist, emits `execution_blocked` event.
3. Routes to Temporal (`TemporalExecutionStreamHelper`) when `EXECUTOR_BACKEND=temporal`.
4. Routes to local executor via `ExecutionOrchestrator` for `EXECUTOR_BACKEND=local`.
5. Supports `step_selection` for targeted partial runs (phases or individual step ids).

This endpoint is the canonical way for the Canvas frontend to trigger execution after the chat thread has produced and approved the plan. It shares the same `_journey_builder_service` singleton as the chat router so HITL workflow tracking (`_active_temporal_workflows`) is consistent.

---

## 13. Where to look in code — quick reference

| Concern | File |
|---------|------|
| Entry point | [start_server.py](../start_server.py) |
| FastAPI app & router wiring | [src/reinvention_ai_integration_hub/app.py](../src/reinvention_ai_integration_hub/app.py) |
| Chat router (stream endpoint) | [src/reinvention_ai_integration_hub/routers/chat.py](../src/reinvention_ai_integration_hub/routers/chat.py) |
| Top-level dispatch + Ask Mode + approval | [src/reinvention_ai_integration_hub/services/journey_builder_service.py](../src/reinvention_ai_integration_hub/services/journey_builder_service.py) |
| Scope routing loop + preamble | [src/reinvention_ai_integration_hub/services/scope_router.py](../src/reinvention_ai_integration_hub/services/scope_router.py) |
| Scoping session (S0/S1/S2 state) | [src/reinvention_ai_integration_hub/services/scoping_session.py](../src/reinvention_ai_integration_hub/services/scoping_session.py) |
| M1 context prep (EM + scoping injection) | [src/reinvention_ai_integration_hub/services/m1_planning_handler.py](../src/reinvention_ai_integration_hub/services/m1_planning_handler.py) |
| EM retrieval + phase detection | [src/reinvention_ai_integration_hub/services/context_builder_service.py](../src/reinvention_ai_integration_hub/services/context_builder_service.py) |
| LLM streaming + plan detection | [src/reinvention_ai_integration_hub/services/planning_stream_handler.py](../src/reinvention_ai_integration_hub/services/planning_stream_handler.py) |
| Plan parsing + SubPhase recovery + agent matching | [src/reinvention_ai_integration_hub/services/workflow_plan_parser.py](../src/reinvention_ai_integration_hub/services/workflow_plan_parser.py) |
| Workflow state machine | [src/reinvention_ai_integration_hub/core/workflow_state_machine.py](../src/reinvention_ai_integration_hub/core/workflow_state_machine.py) |
| Workflow store (state + plan versioning) | [src/reinvention_ai_integration_hub/services/planning_service.py](../src/reinvention_ai_integration_hub/services/planning_service.py) |
| Plan validation | [src/reinvention_ai_integration_hub/core/plan_validator.py](../src/reinvention_ai_integration_hub/core/plan_validator.py) |
| In-memory executor orchestration | [src/reinvention_ai_integration_hub/executor/execution_orchestrator.py](../src/reinvention_ai_integration_hub/executor/execution_orchestrator.py) |
| Sequential step loop | [src/reinvention_ai_integration_hub/executor/step_executor.py](../src/reinvention_ai_integration_hub/executor/step_executor.py) |
| Activity (three-tier: MCP / HTTP / LLM) | [src/reinvention_ai_integration_hub/executor/activity.py](../src/reinvention_ai_integration_hub/executor/activity.py) |
| Ask Mode session | [src/reinvention_ai_integration_hub/services/ask_session.py](../src/reinvention_ai_integration_hub/services/ask_session.py) |
| Intent / approval classifier | [src/reinvention_ai_integration_hub/services/conversation_intent_detector.py](../src/reinvention_ai_integration_hub/services/conversation_intent_detector.py) |
| M1 / GWP intent schema models | [src/reinvention_ai_integration_hub/models/intent_schema.py](../src/reinvention_ai_integration_hub/models/intent_schema.py) |
| EM config | [config/context_builder_config.json](../config/context_builder_config.json) |
| Journey Builder skill | [skills/journey_builder.md](../skills/journey_builder.md) |
| Ask Mode skill | [skills/ask_mode.md](../skills/ask_mode.md) |
| Direct execute router | [src/reinvention_ai_integration_hub/routers/execute.py](../src/reinvention_ai_integration_hub/routers/execute.py) |

---

## 14. Edge cases and key behavioural notes

**EM unavailable on INDICATIVE_JOURNEY:**
The `[EM_UNAVAILABLE]` sentinel is injected and `journey_builder.md` degrades gracefully from model knowledge. The fallback is explicitly toggled by `fallback_to_llm_only=false` in `context_builder_config.json` (currently `false` — meaning EM failure on indicative turns is a hard signal to the LLM, not a silent skip).

**S0 stays in loop until classification:**
The scope routing loop runs every turn until `scope_session.locked=True`. A turn that is still S0 streams the LLM's clarifying MCQ question to the user without creating a workflow. No planning state exists during scoping.

**Scoping Q&A enriches plan descriptions only — not plan structure:**
The `[SCOPING CONTEXT]` block injected into the first planning turn explicitly instructs the LLM to use Q&A answers to tailor *step descriptions*, not to change phase names, step count, or overall structure. Structure is authoritative from Method1.

**Approval always triggers immediate execution:**
There is no Review Gate stop between THINKING and execution. Once the user approves (`UnifiedIntentResult.is_approve`), the workflow transitions `THINKING → APPROVED` and the executor starts in the same streaming response.

**Plan version history:**
`_PLAN_VERSIONS_STORE[workflow_id]` is an in-memory list of `PlanSnapshot` objects. Every successful agent-matching run creates a new snapshot. The user can restore any prior version via the `use_version` intent (emitting a restored `execution_payload_ready`). The DB currently has no `plan_versions` column — the memory store is the source of truth within a server session.

**Unmapped step guard:**
`_find_unmapped_steps(matching_payload)` checks every match for a non-null `primaryAgent`. Execution is blocked and an `execution_blocked` event is emitted when any steps are unmapped. This prevents silent partial executions.

**Ask Mode knowledge gap — no LLM fallback:**
When EM retrieval returns zero results, Ask Mode hard-stops and emits `ask_mode_knowledge_gap` with `fallback_allowed: false`. The gap message is returned without calling the LLM. This is intentional — it prevents hallucinated enterprise-specific answers that look authoritative.

---

*Generated by GitHub Copilot — based on `feat/RIAI-0000-integration-hub-v3` branch, May 2026.*
