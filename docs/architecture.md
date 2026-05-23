# Integration Hub — Architecture Diagrams

## 1. Tech Stack Flow — When Each Component Is Used

```mermaid
flowchart LR
    subgraph "1. Request Entry"
        REQ([User Message])
    end

    subgraph "2. Tenant Setup"
        TC[Read Tenant Config]
        PG[(PostgreSQL)]
        TC ---|"model_config\nskill_config\nagent_registry"| PG
    end

    subgraph "3. Intent Classification"
        INT[Classify Intent]
        LLM1[LiteLLM → Bedrock]
        INT ---|"approve? execute?\nmodify? new?"| LLM1
    end

    subgraph "4. Context Building"
        CTX[Build Context]
        EM[Enterprise Memory]
        CTX ---|"Method1 plans\nRAG chunks\nproject docs"| EM
        KC[Keycloak]
        CTX ---|"OBO token"| KC
    end

    subgraph "5. Plan Generation"
        PLAN[Generate Plan + Payload]
        LLM2[LiteLLM → Bedrock]
        PLAN ---|"skill + context\n→ stream response\n→ EXECUTION_PAYLOAD"| LLM2
    end

    subgraph "6. Journey Store"
        STORE[Create / Attach / Approve]
        TMP1[Temporal\nJourneyStoreWorkflow]
        STORE ---|"THINKING → PLAN_READY\n→ APPROVED"| TMP1
    end

    subgraph "7. Execution"
        EXEC[Execute Steps]
        TMP2[Temporal\nExecutionWorkflow]
        EXEC ---|"DAG ordering\nHITL gates\nstep lifecycle"| TMP2
    end

    subgraph "8. Agent Dispatch"
        AGENT[Dispatch to Agents]
        A2A[A2A Agents\nITSM / Marketplace]
        MCP[MCP Tools]
        LLM3[LiteLLM Fallback]
        AGENT --- A2A
        AGENT --- MCP
        AGENT --- LLM3
    end

    subgraph "9. Streaming"
        SSE[SSE Events → Frontend]
    end

    REQ --> TC
    TC --> INT
    INT --> CTX
    CTX --> PLAN
    PLAN --> STORE
    STORE --> EXEC
    EXEC --> AGENT
    AGENT --> SSE

    style PG fill:#BBDEFB,stroke:#1565C0
    style LLM1 fill:#FFCDD2,stroke:#C62828
    style LLM2 fill:#FFCDD2,stroke:#C62828
    style LLM3 fill:#FFCDD2,stroke:#C62828
    style EM fill:#B2EBF2,stroke:#00838F
    style KC fill:#D1C4E9,stroke:#4527A0
    style TMP1 fill:#C8E6C9,stroke:#2E7D32
    style TMP2 fill:#C8E6C9,stroke:#2E7D32
    style A2A fill:#E1BEE7,stroke:#6A1B9A
    style MCP fill:#FFE0B2,stroke:#E65100
    style SSE fill:#F0F4C3,stroke:#827717
```

---

## 2. Simplified Sequential Flow — 9 Steps with Tech Components

```mermaid
flowchart TD
    A([🧑 User Message]) --> B

    B["① VALIDATE REQUEST\n─────────────────\n• Auth token → Keycloak\n• tenant_id + messages + model\n• 401 / 422 if invalid"]
    B --> C

    C["② LOAD TENANT CONFIG\n─────────────────\n🔵 PostgreSQL\n• model_config (which LLM)\n• skill_config (which .md)\n• agent_registry (A2A endpoints)\n• EM settings (retrieval URL)"]
    C --> D

    D{"③ ACTIVE JOURNEY?\n─────────────────\n🟢 Temporal query"}
    D -->|"Yes → HITL response"| D1["Route to Execution Service\n🟢 Temporal signal"]
    D -->|"No"| E
    D1 --> Z

    E["④ CLASSIFY INTENT\n─────────────────\n🔴 LiteLLM → Bedrock Haiku\n• Keywords: fast-path\n• Ambiguous: LLM classifies\n→ approve | modify | new"]
    E --> F

    F{"⑤ ROUTE\n─────────────────"}
    F -->|"approve/execute"| G1["→ Step ⑧"]
    F -->|"modify/review"| G2["→ Step ⑥ (replan)"]
    F -->|"new journey"| G3["→ Step ⑥"]

    G1 --> H
    G2 --> G
    G3 --> G

    G["⑥ BUILD CONTEXT\n─────────────────\n🟣 Keycloak → OBO token\n🔵 Enterprise Memory → Method1 plans + RAG\n🔴 LiteLLM → Synthesize/condense\n📄 Load skill .md file"]
    G --> GEN

    GEN["⑦ GENERATE PLAN (Stream)\n─────────────────\n🔴 LiteLLM → Bedrock Sonnet\n• System prompt = skill + context\n• Stream chunks → UI via SSE\n• Detect EXECUTION_PAYLOAD JSON\n🟢 Temporal → Create JourneyStoreWorkflow\n• attach_plan → PLAN_READY"]
    GEN --> Z

    H["⑧ EXECUTE JOURNEY\n─────────────────\n🟢 Temporal → approve signal → APPROVED\n🟢 Temporal → Start ExecutionWorkflow\n• Build DAG from plan\n• For each step:\n  🟠 MCP Tool | 🟣 A2A Agent | 🔴 LLM\n• HITL gates → pause + wait"]
    H --> Z

    Z(["⑨ STREAM TO UI\n─────────────────\n📡 SSE events → Canvas\n• content chunks\n• step_lifecycle\n• HITL_request\n• execution_complete"])

    style B fill:#FFF3E0,stroke:#E65100
    style C fill:#BBDEFB,stroke:#1565C0
    style D fill:#C8E6C9,stroke:#2E7D32
    style D1 fill:#C8E6C9,stroke:#2E7D32
    style E fill:#FFCDD2,stroke:#C62828
    style G fill:#E8EAF6,stroke:#283593
    style GEN fill:#FFCDD2,stroke:#C62828
    style H fill:#C8E6C9,stroke:#2E7D32
    style Z fill:#F0F4C3,stroke:#827717
```

---

## 3. High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend (Canvas UI)"
        UI[Canvas Web App]
    end

    subgraph "Integration Hub (Port 8002)"
        subgraph "Journey Builder Service"
            CHAT["/v1/chat/completions/stream\n(SSE Endpoint)"]
            JBS[JourneyBuilderService]
            IC[ConversationIntentDetector]
            CB[ContextBuilderService]
            MCP[MCPConnector → LiteLLM]
            SRB[StreamResponseBuilder]
            FME[FormMetadataExtractor]
        end

        subgraph "Execution Service (Co-located)"
            EXEC_R["/v1/journeys/{id}/execute/stream"]
            JNY_R["/v1/journeys CRUD"]
            PLAN_R["/v1/journeys/{id}/plan/*"]
            INPUT_R["/v1/journeys/{id}/input"]
        end

        ESC[ExecutionServiceClient\nHTTP Bridge]
    end

    subgraph "Temporal Server"
        JStore[JourneyStoreWorkflow\nPlanning State Machine]
        JExec[JourneyExecutionWorkflow\nStep Orchestration + HITL]
    end

    subgraph "External Services"
        LLM[LiteLLM Proxy → Bedrock/Anthropic]
        EM[Enterprise Memory\nRAG Retrieval]
        KC[Keycloak\nAuth + OBO Token]
        PG[(PostgreSQL\nTenant Config)]
    end

    subgraph "A2A Agents"
        ITSM[ITSM Orchestrator Agent\nPort 8082]
        OTHER[Other A2A Agents\nMarketplace]
    end

    subgraph "ITSM Agent Backends"
        SN[ServiceNow API]
        GH[GitHub API]
    end

    UI -->|"POST /v1/chat/completions/stream\n(SSE)"| CHAT
    CHAT --> JBS
    JBS --> IC
    JBS --> CB
    JBS --> MCP
    JBS --> SRB
    JBS --> FME
    JBS -->|"HTTP calls"| ESC
    ESC -->|"Journey CRUD + Plan signals"| JNY_R
    ESC -->|"Plan attach/approve/reject"| PLAN_R
    ESC -->|"Execute + stream SSE"| EXEC_R
    ESC -->|"HITL signals"| INPUT_R

    CB -->|"POST /v1/retrieval"| EM
    CB -->|"OBO token exchange"| KC
    MCP -->|"POST /chat/completions"| LLM

    JNY_R --> JStore
    PLAN_R --> JStore
    EXEC_R --> JExec
    INPUT_R --> JExec

    JExec -->|"A2A JSON-RPC\nmessage/send"| ITSM
    JExec -->|"A2A JSON-RPC"| OTHER

    ITSM -->|"REST API"| SN
    ITSM -->|"REST API"| GH

    JBS -->|"Tenant config"| PG

    style UI fill:#E3F2FD,stroke:#1565C0
    style JBS fill:#FFF3E0,stroke:#E65100
    style JExec fill:#E8F5E9,stroke:#2E7D32
    style ITSM fill:#F3E5F5,stroke:#6A1B9A
    style LLM fill:#FCE4EC,stroke:#C62828
    style EM fill:#E0F7FA,stroke:#00838F
    style JStore fill:#E8F5E9,stroke:#2E7D32
```

---

## 4. Low-Level Sequence — End-to-End Request Flow (Planning → Execution)

```mermaid
sequenceDiagram
    participant UI as Canvas UI
    participant JBS as JourneyBuilderService
    participant IC as IntentDetector
    participant CB as ContextBuilder
    participant EM as Enterprise Memory
    participant MCP as MCPConnector
    participant LLM as LiteLLM → Bedrock
    participant SRB as StreamResponseBuilder
    participant ESC as ExecServiceClient
    participant TS as Temporal Store WF
    participant TE as Temporal Exec WF
    participant A2A as ITSM Agent (A2A)
    participant SN as ServiceNow
    participant GH as GitHub

    Note over UI,SN: ═══ PHASE 1: PLANNING (Conversation Loop) ═══

    UI->>+JBS: POST /v1/chat/completions/stream<br/>"Fix incident INC0010001"
    JBS->>IC: classify_intent(messages)
    IC-->>JBS: intent=neither (first turn)

    Note over JBS: Detect journey phase → INDICATIVE_JOURNEY

    JBS->>CB: build_context(phase=INDICATIVE)
    CB->>EM: POST /v1/retrieval (Method1 search)
    EM-->>CB: sa_plan + chunks
    CB->>LLM: Synthesize/condense plan phases
    LLM-->>CB: Condensed plan steps
    CB-->>JBS: ContextBuildResult (formatted context)

    JBS->>JBS: Inject skill (itsm_engineering.md)<br/>+ EM context into system prompt

    JBS->>ESC: create_journey(tenant_id)
    ESC->>TS: Start JourneyStoreWorkflow
    TS-->>ESC: journey_id
    ESC-->>JBS: journey_id

    JBS->>MCP: chat_completion_stream(messages + tools)
    MCP->>LLM: POST /chat/completions (stream)
    LLM-->>MCP: SSE chunks (plan markdown + EXECUTION_PAYLOAD JSON)

    loop Stream LLM Response
        MCP-->>JBS: SSE chunk
        JBS->>SRB: format_for_client(chunk)
        SRB-->>JBS: formatted SSE event
        JBS-->>UI: data: {type: content, content: ...}\n\n
    end

    Note over JBS: Detect EXECUTION_PAYLOAD in LLM response

    JBS->>JBS: Extract EXECUTION_PAYLOAD JSON
    JBS->>ESC: attach_plan(journey_id, plan + payload)
    ESC->>TS: signal: attach_plan → PLAN_READY

    JBS-->>UI: data: {eventName: planning_complete}\n\n
    JBS-->>UI: data: {eventName: journey_source, eventSource: Method1}\n\n
    JBS-->>UI: data: [DONE]\n\n
    deactivate JBS

    Note over UI,SN: ═══ PHASE 1b: CONTEXT GATHERING (Optional) ═══

    UI->>+JBS: POST stream — "INC0010001"
    JBS->>IC: classify_intent → neither
    Note over JBS: Phase = CONTEXT_GATHERING (form detected)
    JBS->>MCP: Stream LLM (context Q&A)
    MCP->>LLM: Generate next question
    LLM-->>MCP: Urgency question (removed — now auto from SN)
    JBS-->>UI: SSE stream with question form
    deactivate JBS

    Note over UI,SN: ═══ PHASE 2: APPROVAL ═══

    UI->>+JBS: POST stream — "approve" or "execute"
    JBS->>IC: classify_intent(messages, state=PLAN_READY)
    IC-->>JBS: intent=approve_and_execute

    JBS->>ESC: approve_plan(journey_id)
    ESC->>TS: signal: approve_plan → APPROVED

    JBS-->>UI: data: {eventName: planning_approved}\n\n
    JBS-->>UI: data: {eventName: execution_payload_ready}\n\n

    Note over UI,SN: ═══ PHASE 3: EXECUTION ═══

    JBS->>ESC: execute_journey_stream(journey_id)
    ESC->>TE: POST /v1/journeys/{id}/execute/stream
    Note over TE: Start JourneyExecutionWorkflow<br/>Normalize plan → DAG → step order

    loop For each step (1-7)
        TE->>TE: Resolve agent from AgentRegistry
        Note over TE: 3-Tier: MCP Tool → A2A Agent → LLM Fallback

        TE->>A2A: POST / (JSON-RPC 2.0)<br/>{method: "message/send", params: {input: prompt}}
        A2A->>A2A: Route by step_name

        alt Step 1: Collect Ticket Details & History
            Note over A2A: Single round-trip:<br/>incident + KB + similar +<br/>work notes + comments.
            A2A->>SN: GET /api/now/table/incident
            A2A->>SN: GET /api/now/table/sys_journal_field (work notes)
            SN-->>A2A: Incident + journal data (merged)
        else Step 3: Analyze Repository & Generate Fix Plan
            Note over A2A: repo_url + branch + github_token come from<br/>PROJECT_CONTEXT (type=itsm) via<br/>journey metadata. No in-step HITL pause.
            A2A->>GH: GET /repos/{owner}/{repo}
            GH-->>A2A: Repo contents + fix plan
        else Step 4: Confirm Fix Execution (HITL approval)
            A2A-->>TE: HITL_request (approval)
            TE-->>UI: SSE: HITL_request
            UI->>TE: User approves
        else Step 5: Implement Fix
            A2A->>GH: Create branch + commit + PR
            GH-->>A2A: PR URL
        else Step 6: Resolve Ticket (HITL approval)
            A2A-->>TE: HITL_request (approval to resolve)
            TE-->>UI: SSE: HITL_request
            UI->>TE: User approves
            A2A->>SN: PATCH /api/now/table/incident/{sys_id}<br/>state=6, close_code=Solution provided,<br/>work_notes=PR URL
            SN-->>A2A: 200 OK<br/>(message: "Incident is now resolved.")
        else Step 7: Summarize Resolution
            Note over A2A: Deterministic closure report —<br/>synthesises incident + plan + PR +<br/>resolution into a single markdown report.<br/>No external calls.
        end

        A2A-->>TE: TaskResult {state: completed, output}
        TE->>TS: signal: update_step_result
        TE-->>ESC: SSE: step_lifecycle events
        ESC-->>JBS: SSE lines
        JBS-->>UI: data: {eventName: step_lifecycle, status: completed}\n\n
    end

    TE-->>ESC: SSE: execution_complete
    ESC-->>JBS: SSE line
    JBS-->>UI: data: {type: event, eventName: execution_complete}\n\n
    JBS-->>UI: data: [DONE]\n\n
    deactivate JBS
```

---

## 5. Journey Lifecycle — State Machine (Temporal Workflows)

```mermaid
stateDiagram-v2
    [*] --> THINKING: create_journey()

    THINKING --> PLAN_READY: attach_plan signal<br/>(LLM generates EXECUTION_PAYLOAD)
    PLAN_READY --> APPROVED: approve_plan signal<br/>(User says "approve" / "execute")
    PLAN_READY --> THINKING: reject_plan signal<br/>(User says "modify" / "change")
    APPROVED --> THINKING: reject_for_replan signal<br/>(User modifies after approval)
    APPROVED --> EXECUTING: execute_journey_stream()<br/>(Start Temporal ExecutionWorkflow)
    EXECUTING --> HITL_PAUSED: HITL_request event<br/>(Step needs user input)
    HITL_PAUSED --> EXECUTING: hitl_tool_response signal<br/>(User provides input / approves)
    EXECUTING --> COMPLETE: All steps succeed
    EXECUTING --> FAILED: Step fails + abort

    state EXECUTING {
        [*] --> step_pending
        step_pending --> step_running: Activity started
        step_running --> step_completed: Agent returns success
        step_running --> step_failed: Agent returns error
        step_running --> hitl_awaiting: HITL detected<br/>(missing_input / approval)
        hitl_awaiting --> step_running: User responds
        step_completed --> [*]: Next step
        step_failed --> [*]: Abort or continue
    }
```

---

## 6. Step Execution — 3-Tier Model + HITL Detection

```mermaid
flowchart TB
    subgraph "Step Execution Activity (3-Tier)"
        START([Step from DAG]) --> RESOLVE[Resolve Agent<br/>from AgentRegistry]
        RESOLVE --> CHECK{execution_mode?}

        CHECK -->|"mcp"| T1[Tier 1: MCP Tool<br/>e.g. tavily_search]
        CHECK -->|"agent + A2A"| T2[Tier 2: A2A Agent<br/>JSON-RPC 2.0]
        CHECK -->|"agent + HTTP"| T2H[Tier 2: HTTP Agent<br/>Direct REST call]
        CHECK -->|"fallback"| T3[Tier 3: LLM Fallback<br/>via LiteLLM]

        T1 --> HITL_CHK
        T2 --> HITL_CHK
        T2H --> HITL_CHK
        T3 --> HITL_CHK

        HITL_CHK{HITL Needed?}
        HITL_CHK -->|"No"| RESULT
        HITL_CHK -->|"missing_input"| HITL_MI[Emit HITL_request<br/>Wait for signal]
        HITL_CHK -->|"approval"| HITL_AP[Emit HITL_request<br/>Wait for approval]
        HITL_CHK -->|"list_selection"| HITL_LS[Emit HITL_request<br/>Wait for selection]
        HITL_CHK -->|"tool_failure"| HITL_TF[Emit HITL_request<br/>Retry/Skip/Abort]

        HITL_MI --> RESUME[User responds via signal]
        HITL_AP --> RESUME
        HITL_LS --> RESUME
        HITL_TF --> RESUME
        RESUME --> RETRY[Re-execute with<br/>provided inputs]
        RETRY --> RESULT

        RESULT[StepResult<br/>output + output_data]
        RESULT --> INJECT[Inject output_data<br/>into downstream steps<br/>as previous_results]
    end

    subgraph "A2A Protocol Flow (Tier 2)"
        A2A_START[Fetch /.well-known/agent.json] --> SCHEMA[Read input_schema<br/>from agent card]
        SCHEMA --> PAYLOAD[Build JSON-RPC payload<br/>LLM analyzes schema + context]
        PAYLOAD --> SEND[POST / with JSON-RPC 2.0<br/>method: message/send]
        SEND --> PARSE[Parse TaskResult<br/>Extract output + output_data]
    end
```
