# Planning Orchestrator — Agent Activity Event Lifecycle Specification

This document defines the **event protocol** that the Integration Hub backend
emits as SSE (Server-Sent Events) to the frontend. Events describe what the
agent is actively doing at each moment, creating a real-time interactive
experience.

The conversational flow is governed entirely by `journey_builder.md`. This
document only specifies **when and what events to emit** at each stage
transition.

## Event Schema

Every event uses a flat structure with `eventStatus` as the lifecycle label
and all metadata inside `data`:

```json
{
  "type": "event",
  "eventName": "agent_activity",
  "eventStatus": "Thinking | Planning | Awaiting Review | Plan Approved | Executing | Complete",
  "eventMessage": "Context Gathering | Refining | Reviewing | Approved | Executing | Complete",
  "data": {
    "workflow_id": "<id or null>",
    "timestamp": "<ISO8601>",
    "status": "started | in_progress | completed",
    "total_steps": 0,
    "step_number": 1,
    "step_name": "...",
    "execution_payload": {}
  }
}
```

`eventMessage` uses a **fixed label** — not free-form text. The allowed
values are:

| eventStatus       | eventMessage (fixed) |
|-------------------|----------------------|
| Thinking          | `Context Gathering` (started/in_progress) · `Context Gathered` (completed) |
| Planning          | `Refining` (started/in_progress) · `Plan Ready` (completed) |
| Awaiting Review   | `Reviewing`          |
| Plan Approved     | `Approved`           |
| Executing         | `Executing` (started/in_progress) · `Executed` (completed) |
| Complete          | `Complete`           |

Only `workflow_id`, `timestamp`, and `status` are always present inside `data`.
Other fields (`total_steps`, `step_number`, `step_name`, `execution_payload`)
are included only when relevant to the current event.

Content events remain unchanged — they carry actual text, forms, and JSON:

```json
{
  "type": "content",
  "content": "<text chunk>"
}
```

Activity events are interleaved alongside content events. The UI renders
the `eventStatus` as a status indicator while content streams in the chat
area.

## eventStatus → Journey Builder Flow Mapping

Each `eventStatus` maps to a phase of the journey_builder.md conversational
flow. This allows the frontend to know exactly which stage the agent is in.

| eventStatus          | Journey Builder Turns | What Happens                                |
|----------------------|-----------------------|---------------------------------------------|
| **Thinking**         | Turn 1–3              | Greeting, context gathering, Q&A turns      |
| **Planning**         | Turn 4–6              | Step refining, plan generation, building     |
| **Awaiting Review**  | Turn 7 (review gate)  | Plan presented, waiting for user input       |
| **Plan Approved**    | Review gate → approval | User approved the plan                      |
| **Executing**        | Post-approval          | Steps running one by one                    |
| **Complete**         | Post-execution         | Journey finished, PPT offer, wrap-up        |

If in the future you need to say "Thinking = Stage 1" or "Planning = Stage 2",
simply map the `eventStatus` label to your stage number. The protocol itself
does not embed stage numbers — it uses the descriptive labels above.

## Event Mapping Rules

### Greeting & Intent (no events)
- **No activity events.** Plain content events only (chat text, buttons).
- Journey Builder handles greeting and initial intent conversationally.

### Context Gathering (THINKING state)

When the first user message arrives and context gathering begins:

1. Emit `eventStatus: "Thinking"` with `data.status: "started"` and
   `eventMessage: "Context Gathering"`
2. Stream the first context question as `content`
3. On each subsequent user answer → emit `eventStatus: "Thinking"` with
   `data.status: "in_progress"` and `eventMessage: "Context Gathering"`
4. Stream the acknowledgment + next question as `content`
5. When all context is gathered → emit `eventStatus: "Thinking"` with
   `data.status: "completed"` and `eventMessage: "Context Gathered"`

### Plan Generation (THINKING → PLAN_READY transition)

After context is collected and the LLM builds the plan (EXECUTION_PAYLOAD):

1. Emit `eventStatus: "Planning"` with `data.status: "started"` and
   `eventMessage: "Refining"`
2. Stream plan content chunks as `content`
3. When EXECUTION_PAYLOAD JSON is detected → emit `eventStatus: "Planning"`
   with `data.status: "completed"`, `data.total_steps`,
   `data.execution_payload`, and `eventMessage: "Plan Ready"`

### Plan Review (PLAN_READY state)

After the plan is built:

1. Emit `eventStatus: "Awaiting Review"` with `data.status: "started"` and
   `eventMessage: "Reviewing"`
2. Stream the review prompt as `content`
3. Wait for user response (approval, modification, or step refining)

### Step Refinement (PLAN_READY state)

If the journey builder enters step-refining mode:

1. Emit `eventStatus: "Planning"` with `data.status: "in_progress"`,
   `data.step_name`, and `eventMessage: "Refining"`
2. Stream the refinement question as `content`
3. On user answer → emit `eventStatus: "Planning"` with
   `data.status: "in_progress"` and `eventMessage: "Refining"`

### Plan Modification (stays in PLAN_READY)

When user requests changes:

1. Emit `eventStatus: "Planning"` with `data.status: "in_progress"` and
   `eventMessage: "Refining"`
2. Stream modification content as `content`
3. After replan completes → emit `eventStatus: "Planning"` with
   `data.status: "completed"`, `eventMessage: "Plan Ready"`, and updated
   `data.total_steps`
4. Emit `eventStatus: "Awaiting Review"` with `data.status: "started"`

### Plan Approval (PLAN_READY → APPROVED transition)

When user approves:

1. Emit `eventStatus: "Plan Approved"` with `data.status: "completed"` and
   `eventMessage: "Approved"`
2. Stream approval confirmation as `content`

### Execution (APPROVED state)

When user triggers execution:

1. Emit `eventStatus: "Executing"` with `data.status: "started"` and
   `data.total_steps`
2. For each step:
   a. Emit `eventStatus: "Executing"` with `data.status: "in_progress"`,
      `data.step_number`, and `data.step_name`
   b. Stream step output as `content`
   c. Emit `eventStatus: "Executing"` with `data.status: "in_progress"`
      and `eventMessage: "Step N complete"`
3. After all steps → emit `eventStatus: "Executing"` with
   `data.status: "completed"` and `eventMessage: "Executed"`

### Journey Complete (APPROVED → COMPLETE transition)

After all execution finishes:

1. Emit `eventStatus: "Complete"` with `data.status: "completed"` and
   `eventMessage: "Complete"`
2. Stream any post-completion content (PPT offer, etc.) as `content`

## Workflow State Machine Mapping

The internal state machine remains unchanged:

```
THINKING → PLAN_READY (plan_generated)
PLAN_READY → APPROVED (user_approves)
PLAN_READY → THINKING (user_rejects)
APPROVED → COMPLETE (testing_passes)
APPROVED → THINKING (replan)
```

Activity events map to states as follows:

| eventStatus          | Internal State | Transition Event   |
|----------------------|----------------|--------------------|
| Thinking (started)   | THINKING       | *(workflow created)*|
| Planning (completed) | → PLAN_READY   | `plan_generated`   |
| Plan Approved        | → APPROVED     | `user_approves`    |
| Planning (in_progress — mod) | → THINKING | `user_rejects` |
| Executing (completed)| → COMPLETE     | `testing_passes`   |
| Complete             | COMPLETE       | *(terminal)*       |

## Rules

1. Activity events MUST be emitted in real-time as they happen — never
   batched or delayed.
2. Every event with `data.status: "started"` MUST eventually have a
   matching event with `data.status: "completed"` for the same
   `eventStatus`.
3. The `data` object MUST always contain `workflow_id`, `timestamp`, and
   `status`. Other fields are included only when relevant.
4. `eventMessage` MUST use one of the fixed labels defined in the schema
   table above. Do NOT use free-form or dynamic text.
5. Content events (`type: "content"`) carry the actual conversation text
   and are independent of activity events. Both stream simultaneously.
6. `data.workflow_id` is null until a workflow is created. Once set,
   include it in every subsequent activity event.
7. Do NOT emit activity events during greeting and initial intent turns.
   These are pure conversational turns with content events only.
8. There is no parent→child hierarchy. Each event is a flat, self-contained
   unit. The `eventStatus` label tells the frontend which lifecycle phase
   the agent is in.
