# A2A (Agent-to-Agent) Architecture in the Integration Hub

## 1. Overall Flow

```
User Request
    │
    ▼
IH Journey Builder (plans steps + matches agents)
    │  SingleShotAgentMatcher (LLM-based agent ranking)
    │  hybrid_agent_matcher.py → LLM + A2A capability scoring
    ▼
Execution Service (Temporal Workflow)
    │  execution_orchestrator.py → Temporal activities
    │  activity.py → step executor (3 tiers)
    ▼
A2ACaller (core/a2a_caller.py)  ← the actual wire layer
    │  Layer 1: Discovery  (/.well-known/agent.json)
    │  Layer 2: JSON-RPC 2.0 envelope
    │  Layer 3: Schema-aware message builder
    ▼
Remote A2A Agent (e.g. ITSM-Agents-A2A-V3)
    │  POST /  or  POST /a2a
    │  method: "message/send"
    ▼
Task Result
```

---

## 2. Key Source Files

| File | Role |
|------|------|
| `src/execution_service/executor/activity.py` | Step executor — detects A2A protocol, calls `_call_agent_via_a2a()` |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | Wire layer — 3-layer A2A caller (discovery → JSON-RPC → message builder) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Task delegation model (`DelegatedTask`, `AgentMatch`, state machine) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | Agent card discovery via well-known endpoint |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | LLM + A2A capability scoring for agent selection |
| `ITSM-Agents-A2A-V3/app/main.py` | Example remote A2A agent (server side, ITSM orchestrator) |
| `ITSM-Agents-A2A-V3/app/models/responses.py` | A2A response models (`A2ATaskStatus`, `A2ATaskResult`, `A2AResponse`) |

---

## 3. How `activity.py` Triggers A2A

In the `execute()` method's Tier-2 agent path:

```python
# Detects A2A protocol from agent registry config
if protocol == AgentProtocol.A2A:
    output, tier2_output_data = await self._call_agent_via_a2a(context)
    model_used = f"a2a:{agent_url}"
```

`_call_agent_via_a2a()` performs the following steps in order:

1. Resolves agent URL from the registry (`agent.url` or `agent.runtime.http_config.base_url`)
2. Resolves timeout and auth headers from runtime config
3. Builds `data_part` from `input_schema` using **deterministic field mapping**
4. Falls back to **LLM extraction** for any unfilled required fields (calls `_llm_analyze_tool_payload`)
5. Raises **HITL** (`_hitl_pause`) when the LLM cannot fill required fields
6. Decodes `base64:` / `rawtoken:` encoded sensitive values before sending
7. Injects upstream step `output_data` via two strategies (see §5)
8. Dispatches through `A2ACaller.send_message()`
9. Runs the **`input-required` retry loop** (max 3 retries via HITL)
10. Calls `_extract_a2a_output()` to parse the response

---

## 4. Task State / Lifecycle

### IH-Side Tracking (`DelegatedTask` in `a2a_client_agent.py`)

```
SUBMITTED → WORKING → COMPLETED
                   ↘ FAILED
                   ↘ CANCELED
```

Every state transition is appended to `state_history[]`:

```python
task.state_history.append({
    "from": previous_state,
    "to": new_state,
    "timestamp": datetime.utcnow().isoformat(),
    "reason": reason,
})
```

### Remote Agent Response State (`A2ATaskStatus` in `responses.py`)

| `state` | Meaning |
|---------|---------|
| `"completed"` | Task done, artifacts populated |
| `"failed"` | Error — `status.message` contains the reason |
| `"input-required"` | Agent needs more user input → triggers HITL pause |

> **Note:** `DelegatedTask` state is tracked **in-memory only** (not persisted to Temporal or Postgres). The Temporal-side lifecycle is managed via `StepResult.status` (SUCCESS / FAILED) in `activity.py`. `A2AClientAgent` is primarily used for **agent matching and scoring** (`AgentMatch`), not for the actual wire execution, which goes directly through `A2ACaller`.

---

## 5. Wire Protocol (`A2ACaller`)

### Three Layers

| Layer | What it does |
|-------|-------------|
| **Layer 1 — Discovery** | `GET /.well-known/agent.json` → fetches agent card + skills. Tries `agent-card.json` as fallback (LiteLLM convention). |
| **Layer 2 — JSON-RPC 2.0 Envelope** | `POST /` with standard envelope. Raises `A2AJsonRpcError` on `"error"` in response. |
| **Layer 3 — Message Builder** | Builds `params` dynamically. `kind: text` for plain prompts, `kind: data` for structured fields, or both. |

### Request Envelope

```json
{
  "jsonrpc": "2.0",
  "id": "<uuid>",
  "method": "message/send",
  "params": {
    "message": {
      "role": "user",
      "messageId": "msg-<hex12>",
      "parts": [
        {"kind": "data", "data": {"input": "...", "session_id": "..."}},
        {"kind": "text", "text": "<prompt>"}
      ]
    }
  }
}
```

### Part Selection Logic

| Caller provides | `parts` built |
|----------------|--------------|
| `user_input` only | `[{"kind": "text", "text": "..."}]` |
| `data` only | `[{"kind": "data", "data": {...}}]` |
| Both | `[text part, data part]` |

---

## 6. Upstream Output Injection (Step Chaining)

When a step has previous step results, `_call_agent_via_a2a()` injects them via two strategies:

### Strategy 1 — Direct Field Match
If an upstream `output_data` key matches a downstream `input_schema` field name exactly, the value is injected directly into `data_part`.

```python
for field_name in input_schema:
    if field_name not in data_part and field_name in prev.output_data:
        data_part[field_name] = prev.output_data[field_name]
```

### Strategy 2 — Prompt Enrichment (fallback)
When no direct field match exists, the entire upstream `output_data` is serialised as a JSON block and appended to the prompt/input field:

```
<original prompt>

--- Upstream Step Output ---
{
  "ticket": { ... },
  "repository": "...",
  ...
}
```

The ITSM orchestrator agent reads this block via `_extract_upstream_output_data()` to recover previous step results.

---

## 7. `input-required` / HITL Retry Loop

```
A2ACaller.send_message()
    ↓
_detect_a2a_input_required(result)
    Checks: status.state == "input-required"        (A2A spec)
         OR data_part.needs_user_input == true       (custom extension)
            AND required_fields[] is non-empty
    ↓ (if detected)
_hitl_pause(context, {
    scenario: MISSING_INPUT,
    required_fields: [...],
    message: "Agent needs additional input"
})
    ↓ (UI form shown to user, user fills fields)
Merge provided_inputs into data_part
    ↓
Re-call A2ACaller.send_message()  — up to 3 retries
    ↓
Normal response → _extract_a2a_output()
```

---

## 8. Response Parsing (`_extract_a2a_output`)

```
result (dict — JSON-RPC "result")
    │
    ├── result.status.state == "failed"
    │       → raise RuntimeError (surfaces as StepResult.FAILED)
    │
    ├── result.artifacts[].parts[]           ← primary path
    │       ├── kind="text"  → display_output (shown to user in UI)
    │       └── kind="data"  → output_data    (injected into next step)
    │
    ├── result.message.parts[]               ← fallback
    │       ├── kind="text"  → display_output
    │       └── kind="data"  → output_data
    │
    └── Flat top-level fields                ← legacy fallback
```

`display_output` is stored in `StepResult.output` and rendered in the UI.  
`output_data` is stored in `StepResult.output_data` and passed to downstream steps as dependency data.

---

## 9. ITSM Agent — Server Side (`ITSM-Agents-A2A-V3`)

The ITSM orchestrator is a reference implementation of an A2A agent. It exposes:

- `GET /.well-known/agent.json` — Agent Card discovery endpoint
- `POST /` and `POST /a2a` — JSON-RPC 2.0 message handler

### Step Routing

The agent extracts the **step name** from the synthesised prompt and routes accordingly:

```python
user_text → _parse_prompt_for_step_context()  → step_name (lowercased)
user_text → _extract_upstream_output_data()   → upstream JSON block
data_parts → direct_fields                    → context dict
```

| Step name match | Handler |
|----------------|---------|
| `"collect ticket" + "history"` | `_handle_collect_ticket_and_history()` |
| `"collect ticket"` | `_handle_ticket_retrieval()` |
| `"search ticket"` | `_handle_search_tickets()` |
| `"analyze repository" + "fix plan"` | `_handle_analyze_and_generate_fix_plan()` |
| `"generate fix plan"` | `_handle_generate_fix_plan()` |
| `"implement fix"` / `"apply fix"` | `_handle_apply_fix()` |
| `"resolve ticket"` / `"update ticket"` | `_handle_update_ticket()` |
| `"confirm fix"` | `_handle_confirm_fix()` |

> **Important:** merged step branches (e.g. "collect ticket + history", "analyze + fix plan") are evaluated **before** their individual counterparts to prevent substring short-circuit matching.

### Response Shape

```json
{
  "jsonrpc": "2.0",
  "id": "<echo of request id>",
  "result": {
    "id": "<task_id>",
    "status": { "state": "completed" },
    "artifacts": [{
      "name": "result",
      "parts": [
        { "type": "text", "text": "<markdown summary for UI>" },
        { "type": "data", "data": { "ticket": {}, "plan": {}, "..." : "..." } }
      ]
    }]
  }
}
```

---

## 10. Agent Matching (Pre-execution)

Before execution, agents are selected via the **hybrid matcher** (`hybrid_agent_matcher.py`):

1. **LLM stage** — `SingleShotAgentMatcher` asks the LLM to infer required skills from the workflow step description.
2. **A2A scoring stage** — `A2AClientAgent` scores all registered agents against the inferred skills using deterministic capability matching (skill ID overlap, input/output mode compatibility, provider preference).
3. Produces a ranked `List[AgentMatch]` with `match_score` (0–1) and `score_breakdown`.
4. The top-ranked agent's registry entry (`AgentProtocol.A2A`, `agent.url`) is used by `_call_agent_via_a2a()` at execution time.

---

## 11. Sensitive Value Encoding

The planning phase may encode sensitive values in step descriptions to avoid plaintext exposure during plan review:

| Format | Example | Decoded to |
|--------|---------|-----------|
| `base64:<encoded>` | `base64:Z2hwX...` | Raw bytes → UTF-8 string |
| `rawtoken:<value>` | `rawtoken:ghp_abc123` | Strips prefix, passes value as-is |

Both the HTTP agent path (`_call_agent_api_directly`) and the A2A path (`_call_agent_via_a2a`) decode these before sending to the agent. Values are extracted from step descriptions via regex and from `data_part` fields.
