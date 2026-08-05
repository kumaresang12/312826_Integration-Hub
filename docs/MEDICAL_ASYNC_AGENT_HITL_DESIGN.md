# Medical Async Agent - Callback and HITL Design

## Overview
The Medical Medicine Agent is an external async HTTP service that:

- Accepts execution requests from IH.
- Sends progress and HITL callbacks to IH webhook.
- Parks at sequential human gates.
- Resumes only when IH posts to the agent resume API.
- Returns final educational output after all gates clear.

The implementation lives in medical_medicine_agent/app.py.

## Endpoints
### 1) Start execution
POST /execute

Request fields:

- query
- callback_url
- workflow_id
- run_id (optional)
- step_id
- agent_id

Behavior:

- Returns 202 immediately.
- Starts background task _run_and_callback.

### 2) Resume a pending gate
POST /api/medical/resume

Request fields:

- workflow_id
- gate_id
- decision
- note (optional)
- user_input (optional)

Behavior:

- Validates a pending gate exists for the workflow.
- Validates gate_id matches the currently parked gate.
- Sets decision/note/user_input and releases the gate event.

### 3) Health
GET /health

## HITL Model
Exactly 6 gates are defined in HITL_GATES:

1. scope_review (approval)
2. contraindications_review (text)
3. interactions_review (text)
4. side_effects_review (text)
5. urgent_warnings_review (approval)
6. final_response_review (approval)

The gate loop is strictly sequential in _run_and_callback.

Internal parking behavior:

- Each gate creates an asyncio.Event.
- Pending state is stored in _pending_approvals[workflow_id].
- Agent waits on that single event.
- On resume, event is set and processing continues to next gate.

This guarantees one active gate at a time.

## Callback Contract to IH
The agent posts to callback_url with base metadata:

- workflow_id
- run_id
- step_id
- agent_id

And payload fields:

- event_type: progress or hitl
- status
- progress
- message
- output/output_data/data depending on event

### Progress callback shape
~~~json
{
  "workflow_id": "exec-ihtenant1-WF_123456_78",
  "run_id": "run-123",
  "step_id": "1",
  "agent_id": "medical-medicine-async-001",
  "event_type": "progress",
  "status": "processing",
  "progress": 30,
  "message": "Checking safety considerations and common interactions."
}
~~~

### Approval HITL callback shape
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
    "approval_mode": "pre",
    "plan_summary": "Approve the urgent warning-signs review.",
    "steps": ["Urgent Warnings Review"],
    "timeout_hours": 24
  }
}
~~~

### Text-input HITL callback shape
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

## Final Output
After all 6 gates pass, the agent emits progress updates at 20, 30, and 100.

The completed callback includes output_data.hitl_inputs with user text captured from the 3 text gates.

~~~json
{
  "event_type": "progress",
  "status": "completed",
  "progress": 100,
  "output_data": {
    "response": "...",
    "disclaimer": "General educational information; not medical advice.",
    "hitl_inputs": {
      "contraindications_review": "...",
      "interactions_review": "...",
      "side_effects_review": "..."
    }
  }
}
~~~

## Reject/Timeout Behavior
- Approval reject stops execution and emits failed progress event.
- Text timeout returns Text input timed out and fails the run.
- Approval timeout returns Approval timed out and fails the run.

## Sequence Diagram
~~~mermaid
sequenceDiagram
    participant IH as Integration Hub
    participant AG as Medical Agent
    participant UI as Canvas UI

    IH->>AG: POST /execute
    AG-->>IH: 202 Accepted

    AG->>IH: callback event_type=hitl (approval/text)
    IH->>UI: SSE HITL_request card
    UI->>IH: POST /v1/journeys/{id}/input
    IH->>AG: POST /api/medical/resume
    AG-->>IH: 202 Accepted

    AG->>IH: callback event_type=progress (20, 30)
    AG->>IH: callback event_type=progress completed (100)
    IH->>UI: SSE progress + completion
~~~

## To Run the Agent
~~~
uvicorn medical_medicine_agent.app:app --host 0.0.0.0 --port 8010
~~~

## Key Rules
1. Only one gate can be pending per workflow_id.
2. Gate identity must round-trip via gate_id.
3. Scenario must round-trip without rewriting:
   - medical_medicine_approval
   - medical_medicine_input
4. Text gate resumes should include user_input.
5. Callback errors are terminal for the agent background task.
