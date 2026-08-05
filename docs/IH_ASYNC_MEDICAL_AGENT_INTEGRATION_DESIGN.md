# IH + Medical Async Agent - Event Streaming and HITL Design

## Overview
Integration Hub executes the medical agent in async mode and keeps Temporal in control of journey state while receiving callback-driven updates.

Goals implemented:

- Accept async callback events from external medical agent.
- Stream callbacks to Canvas via Temporal event history + SSE.
- Support mixed HITL cards:
  - Approval cards for medical_medicine_approval.
  - Text-input cards for medical_medicine_input.
- Keep HITL interaction sequential (no duplicate generic async card for this agent).
- Resume external agent through IH input route.

## Components and Files
| Component | File | Role |
|---|---|---|
| Async callback webhook router | src/execution_service/routers/async_agent_callback.py | Receives agent callbacks and signals Temporal workflow |
| Temporal client callback bridge | src/execution_service/core/temporal_client.py | Sends async_agent_callback_signal with workflow_id/run_id |
| Workflow callback signal handler | src/execution_service/executor/temporal/workflow.py | Persists callback events, emits HITL/progress StepEvents, terminal resume |
| HITL event suppression for medical agent | src/execution_service/executor/temporal/tool_execution_handler.py | Hides redundant async_agent_polling card for medical-medicine-async-001 |
| SSE formatter | src/execution_service/executor/event_formatter.py | Emits HITL_request payloads including gate_id for approval + conversational |
| Input bridge to agent resume API | src/execution_service/routers/input.py | Routes medical_medicine_approval/input to medical agent /api/medical/resume |
| Agent invocation payload construction | src/execution_service/executor/activity.py | Injects callback_url/workflow metadata into async agent request |
| Router registration | src/execution_service/app.py | Mounts async-agent router in service app |
| Frontend event handling | test-chat.html | Preserves scenario and gate_id when posting HITL responses |

## IH-Side Implemented Behavior
### 1) Async callback endpoint
Endpoint:

- POST /v1/async-agent/callback

Accepted payload model includes:

- workflow_id
- run_id
- step_id
- agent_id
- event_type: progress or hitl
- status
- progress
- message
- output
- output_data
- data

On receive:

1. Router converts request to payload dict.
2. Calls client.send_async_agent_callback(workflow_id, run_id, payload).
3. Returns 202 accepted.

### 2) Workflow signal mapping
In async_agent_callback_signal:

- If event_type is hitl:
  - Read scenario from payload.data.scenario.
  - scenario=medical_medicine_input -> emit TOOL_AWAITING_CONVERSATIONAL.
  - Otherwise emit TOOL_AWAITING_APPROVAL.
  - Preserve hitl_context fields including scenario, gate_id, step_id, tool_name, progress.

- If event_type is progress:
  - Emit ASYNC_AGENT_CALLBACK event for stream visibility.

- If status is terminal (completed/success/failed/error):
  - Build synthetic HITL response scenario=async_agent_polling.
  - decision=accept for success/completed, reject for failed/error.
  - Forward output/output_data.
  - Pass to self._hitl.handle_tool_hitl_signal to unblock paused step.

### 3) Suppress duplicate generic async card
In tool_execution_handler._should_emit_tool_hitl_event:

- scenario async_agent_polling is not emitted as HITL card when tool_name is medical-medicine-async-001.

Result:

- Users only see medical gate cards.
- They do not see a redundant generic async-agent polling card.

### 4) SSE payload enrichment
In event_formatter for HITL_request:

- tool_awaiting_approval includes gate_id.
- tool_awaiting_conversational includes prompt and gate_id.

This allows frontend to route exact gate responses.

### 5) Input router medical bridge
In /v1/journeys/{journey_id}/input:

- Detect scenario in {medical_medicine_approval, medical_medicine_input}.
- POST to MEDICAL_AGENT_RESUME_URL (default http://localhost:8010/api/medical/resume).
- Forward:
  - workflow_id as execution_workflow_id
  - gate_id
  - decision
  - note
  - user_input from payload.user_message

This bypasses normal step/tool resume branching for these medical gates.

### 6) Activity-side callback URL wiring
When agent runtime http_config.async_execution=true:

- callback_url is set from:
  1) http_config.callback_url, else
  2) ASYNC_AGENT_CALLBACK_URL env, else
  3) http://host.docker.internal:8001/v1/async-agent/callback

Along with workflow_id, run_id, step_id, and agent_id.

## Frontend Contract (test-chat.html)
For tool_awaiting_conversational and tool_awaiting_approval:

- Read scenario from incoming event (do not hardcode).
- Read gate_id from incoming event.
- Include both scenario and gate_id in sendHITLToolResponse payload.

This is required for deterministic resume of the exact pending gate.

## End-to-End Runtime Flow
### Phase A - Async kickoff
1. IH executes medical step via Tier-2 HTTP agent path.
2. IH includes callback_url and workflow metadata in execute payload.
3. Agent returns quickly and runs in background.
4. IH enters async_agent_polling HITL wait path.

### Phase B - Medical HITL loop
1. Agent emits hitl callback for one gate.
2. IH workflow emits:
   - TOOL_AWAITING_APPROVAL for approval scenario.
   - TOOL_AWAITING_CONVERSATIONAL for text scenario.
3. SSE publishes HITL_request card.
4. User responds in Canvas.
5. Canvas sends /input with scenario + gate_id (+ decision or user_message).
6. IH input router calls medical /api/medical/resume.
7. Agent unblocks that gate and moves to next sequential gate.

### Phase C - Completion
1. Agent emits terminal progress callback with output/output_data.
2. IH workflow emits ASYNC_AGENT_CALLBACK.
3. IH workflow synthesizes async_agent_polling decision accept/reject.
4. HITL handler unblocks paused step.
5. Journey continues.

## Sequence Diagram
~~~mermaid
sequenceDiagram
    participant IH as IH Activity/Workflow
    participant AG as Medical Agent
    participant CB as Callback Router
    participant UI as Canvas

    IH->>AG: POST execute (callback_url, workflow_id, run_id, step_id)
    AG-->>IH: 202 accepted
    IH->>IH: Pause on async_agent_polling wait

    AG->>CB: POST /v1/async-agent/callback event_type=hitl
    CB->>IH: send_async_agent_callback signal
    IH->>UI: SSE HITL_request (approval or conversational with gate_id)

    UI->>IH: POST /v1/journeys/{id}/input (scenario, gate_id, decision/user_message)
    IH->>AG: POST /api/medical/resume
    AG-->>IH: 202 accepted

    AG->>CB: POST callback status=completed/success
    CB->>IH: async_agent_callback_signal
    IH->>IH: handle_tool_hitl_signal(scenario=async_agent_polling, decision=accept)
    IH->>UI: SSE progress/completion
~~~

## Example Callback Payloads
### Approval gate callback
~~~json
{
  "workflow_id": "exec-ihtenant1-WF_123456_78",
  "run_id": "run-123",
  "step_id": "1",
  "agent_id": "medical-medicine-async-001",
  "event_type": "hitl",
  "status": "processing",
  "progress": 70,
  "message": "Approve the urgent warning-signs review.",
  "data": {
    "scenario": "medical_medicine_approval",
    "gate_id": "urgent_warnings_review",
    "plan_summary": "Approve the urgent warning-signs review.",
    "steps": ["Urgent Warnings Review"],
    "timeout_hours": 24
  }
}
~~~

### Text gate callback
~~~json
{
  "workflow_id": "exec-ihtenant1-WF_123456_78",
  "run_id": "run-123",
  "step_id": "1",
  "agent_id": "medical-medicine-async-001",
  "event_type": "hitl",
  "status": "processing",
  "progress": 40,
  "message": "List medicines or substances to check for interactions.",
  "data": {
    "scenario": "medical_medicine_input",
    "gate_id": "interactions_review",
    "prompt": "List medicines or substances to check for interactions.",
    "timeout_hours": 24
  }
}
~~~

## Key Design Rules
1. Temporal workflow can receive signals while paused.
2. Scenario drives HITL UI type:
   - medical_medicine_approval -> approve/reject card
   - medical_medicine_input -> text-input card
3. gate_id must be preserved across callback -> SSE -> /input -> resume.
4. Medical agent is resumed via HTTP from input router.
5. Duplicate async polling card is intentionally suppressed for this agent.
6. Terminal callback status is what unblocks async_agent_polling wait.

## Validation and Tests
Focused tests in tests/test_async_medical_agent.py validate:

- 3 approval + 3 text gates.
- text gate parking until user_input is provided.
- approval and conversational SSE formatting with scenario + gate_id.
- callback forwarding to workflow_id/run_id.
- final output includes hitl_inputs.
