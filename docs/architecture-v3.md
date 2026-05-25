# Integration Hub (IH) — Component Architecture v3

> Request orchestration · plan generation · human-in-the-loop · agent dispatch

## How to import into draw.io

1. Go to **[app.diagrams.net](https://app.diagrams.net)** (or open the desktop app)
2. Create a new diagram
3. In the menu: **Extras → Edit Diagram**
4. In the format dropdown (top-left of the dialog) select **"Mermaid"**
5. Paste the Mermaid code block below (everything inside the triple backticks)
6. Click **OK**

> **Tip:** Each diagram below is a separate Mermaid block. In draw.io, add each as its own page: click **"+"** → **"Mermaid"**, paste the block, click **OK**.

---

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

    subgraph "3. Scope + Intent"
        SC[Classify Scope + Intent]
        LLM0[LiteLLM → Bedrock]
        SC ---|"S0 ambiguous · S1 out-of-domain\nS2 M1 Enterprise · S3 GWP Codegen\nstructured schema · blocking fields"| LLM0
        SS[(ScopingSession Store)]
        SC ---|"per-conv state\nlocked · bucket"| SS
    end

    subgraph "4. Context Building"
        CTX[Build Context]
        EM[Enterprise Memory]
        CTX ---|"S2 EM retrieval RAG M1 anchor\nS3 GWP synthesis condensed steps"| EM
        KC[Keycloak]
        CTX ---|"OBO token"| KC
    end

    subgraph "5. Plan Generation"
        PLAN[Generate + Validate Plan]
        LLM2[LiteLLM → Bedrock]
        PLAN ---|"skill + context stream\nplan extraction validation\nCoT evaluation"| LLM2
    end

    subgraph "6. Journey Store"
        STORE[Attach + Store Plan]
        TMP1[Temporal JourneyStoreWorkflow]
        STORE ---|"THINKING PLAN_READY APPROVED"| TMP1
    end

    subgraph "7. Execution"
        EXEC[Execute Steps]
        TMP2[Temporal JourneyExecutionWorkflow]
        EXEC ---|"DAG ordering HITL gates\nstep lifecycle retries"| TMP2
    end

    subgraph "8. Agent Dispatch"
        AGENT[Dispatch to Agent]
        A2A[A2A Agents JSON-RPC 2.0]
        MCPT[MCP Tools]
        LLM3[LiteLLM Fallback]
        AGENT --- A2A
        AGENT --- MCPT
        AGENT --- LLM3
    end

    subgraph "9. Streaming"
        SSE[SSE Events Canvas]
    end

    REQ --> TC
    TC --> SC
    SC --> CTX
    CTX --> PLAN
    PLAN --> STORE
    STORE --> EXEC
    EXEC --> AGENT
    AGENT --> SSE

    style PG fill:#BBDEFB,stroke:#1565C0
    style LLM0 fill:#FFCDD2,stroke:#C62828
    style LLM2 fill:#FFCDD2,stroke:#C62828
    style LLM3 fill:#FFCDD2,stroke:#C62828
    style EM fill:#B2EBF2,stroke:#00838F
    style KC fill:#D1C4E9,stroke:#4527A0
    style TMP1 fill:#C8E6C9,stroke:#2E7D32
    style TMP2 fill:#C8E6C9,stroke:#2E7D32
    style A2A fill:#E1BEE7,stroke:#6A1B9A
    style MCPT fill:#FFE0B2,stroke:#E65100
    style SSE fill:#F0F4C3,stroke:#827717
    style SS fill:#BBDEFB,stroke:#1565C0
```

---

## 2. Sequential Flow — Request Path Step by Step

```mermaid
flowchart TD
    A([User Message]) --> B

    B["① VALIDATE REQUEST\n─────────────────\n• Auth token → Keycloak\n• tenant_id + messages + model\n• 401 / 422 if invalid"]
    B --> C

    C["② LOAD TENANT CONFIG\n─────────────────\n🔵 PostgreSQL\n• model_config (which LLM)\n• skill_config (which .md)\n• agent_registry (A2A endpoints)\n• EM settings (retrieval URL)"]
    C --> D

    D{"③ ACTIVE JOURNEY?\n─────────────────\n🟢 PlanningService"}
    D -->|"Yes — HITL signal"| D1["Route to HITL Input Handler\n🟢 Temporal signal → resume"]
    D -->|"Yes — approve / execute"| D2["Route to Execution\n→ Step ⑦"]
    D -->|"No"| E
    D1 --> Z
    D2 --> H

    E["④ CLASSIFY SCOPE + INTENT\n─────────────────\n🔴 LiteLLM (scoping LLM)\nS0 ambiguous → clarifying Q\nS1 out-of-domain → reject\nS2 M1 Enterprise → EM path\nS3 GWP Codegen → synthesis path\n\nState stored in ScopingSessionStore\n(locked per conversation)"]
    E --> F

    F{"⑤ ROUTE BY SCOPE\n─────────────────"}
    F -->|"S2 — M1 Enterprise"| G1["M1PlanningHandler\nEM retrieval · M1 seed anchor\nedit anchor + UUID→step-num map\nask handoff injection"]
    F -->|"S3 — GWP Codegen"| G2["GWPJourneyHandler\nGWP synthesis\ncondensed steps\nno EM retrieval"]

    G1 --> GEN
    G2 --> GEN

    GEN["⑥ GENERATE PLAN (Stream)\n─────────────────\n🔴 LiteLLM → Bedrock Sonnet\n• System prompt = skill + context + anchor\n• Stream chunks → UI via SSE\n• Extract + validate plan JSON\n✅ PlanValidator · WorkflowPlanParser\n🔍 EvaluationService (CoT scoring)\n🟢 Temporal → Create JourneyStoreWorkflow\n• attach_plan → PLAN_READY"]
    GEN --> Z

    H["⑦ EXECUTE JOURNEY\n─────────────────\n🟢 Temporal → approve signal → APPROVED\n🟢 Start JourneyExecutionWorkflow\n• Normalise plan → DAG\n• StepExecutor: 3-Tier Cascade\n  🟠 Tier 1: MCPToolMatcher → MCP Tool\n  🟣 Tier 2: HybridAgentMatcher → A2A / HTTP\n  🔴 Tier 3: LiteLLM Fallback\n• HITL gates → pause + wait for signal"]
    H --> Z

    Z(["⑧ STREAM TO UI\n─────────────────\n📡 SSE events → Canvas\n• content chunks\n• planning_complete\n• step_lifecycle\n• HITL_request\n• execution_complete"])

    style B fill:#FFF3E0,stroke:#E65100
    style C fill:#BBDEFB,stroke:#1565C0
    style D fill:#C8E6C9,stroke:#2E7D32
    style D1 fill:#C8E6C9,stroke:#2E7D32
    style D2 fill:#C8E6C9,stroke:#2E7D32
    style E fill:#FFCDD2,stroke:#C62828
    style F fill:#FFECB3,stroke:#F57F17
    style G1 fill:#E8EAF6,stroke:#283593
    style G2 fill:#E0F7FA,stroke:#006064
    style GEN fill:#FFCDD2,stroke:#C62828
    style H fill:#C8E6C9,stroke:#2E7D32
    style Z fill:#F0F4C3,stroke:#827717
```

---

## 3. High-Level Architecture — v3 (accurate)

```mermaid
flowchart TB
    CANVAS["Canvas UI\nSSE consumer"]

    subgraph "Integration Hub — FastAPI :8002"
        direction TB

        subgraph "API + Auth"
            EP["/v1/chat/completions/stream\n/v1/execute/stream"]
            AUTH["Auth Gate\nKeycloak JWT → validate_token\nScope token → verify_scope_token\nClient context injected into messages"]
        end

        subgraph "JourneyBuilderService — main orchestrator"
            CID["ConversationIntentDetector\nActive journey? HITL signal? Approve/Execute?"]
            SCOPE["ScopeRouter + ScopingSessionStore\nLiteLLM Haiku classifier\nS0 ambiguous → clarifying Q\nS1 out-of-domain → reject\nS2 M1 Enterprise → M1PlanningHandler\nper-conv state locked in memory"]
            M1H["M1PlanningHandler  S2\nEM retrieval · M1 seed anchor\nedit anchor · UUID→step-num map\nask handoff injection"]
            CBS["ContextBuilderService\nRAG assembly · phase detection\nOBO token exchange for EM auth"]
            ASK["AskSession\nPre-planning Q and A mode\nblocking fields resolved here"]
            DOC["DocumentProcessor\nFile uploads · S3 presigned fetch\nclient doc context injection"]
        end

        subgraph "Planning — PlanningStreamHandler"
            PSH["LiteLLM stream → Bedrock\nplan JSON extraction\nWorkflowPlanParser + PlanValidator"]
            EVAL["EvaluationService\nCoT scoring · judge model call\nrejects low-quality plans"]
            PS["PlanningService\nWorkflow state machine\nTHINKING → PLAN_READY → APPROVED\nworkflow CRUD in PostgreSQL"]
        end

        subgraph "Execution"
            EO["ExecutionOrchestrator\nDAG normaliser · step ordering\nstep lifecycle SSE emitter"]
            SE["StepExecutor — 3-Tier Cascade\nTier 1  MCPToolMatcher → registered MCP tool\nTier 2  HybridAgentMatcher → HTTP agent from registry\nTier 3  LiteLLM fallback — no agent matched"]
            HITL["HITLHandler\npre-flight dep check → hitl_awaiting_selection\napproval_mode=pre → pause before step\napproval_mode=post → review after step\n24h timeout auto-continues"]
        end
    end

    subgraph "Temporal"
        JSW["JourneyStoreWorkflow\nattach_plan signal\nPLAN_READY state"]
        JEW["JourneyExecutionWorkflow\nstep orchestration\nstep_approval_signal\nstep_selection_signal"]
    end

    subgraph "External Services"
        KC["Keycloak\nJWT JWKS validation\nOBO token exchange"]
        LLM["LiteLLM Proxy\nBedrock Claude Sonnet 3.5\nHaiku classifier"]
        EM["Enterprise Memory\nRAG retrieval endpoint\nM1 seed + edit anchors"]
        PG[("PostgreSQL  AWS RDS\ntenant_config\nworkflow state + plan versions\nagent_registry")]
    end

    subgraph "Agents — registered in config + seeded to PG"
        AGENTS["HTTP Agents\nhyperscalar · framework · a2a protocol\nmatched by HybridAgentMatcher\nskill inference + capability scoring"]
        MCPT["MCP Tools\nMCPToolMatcher\nregistered tool calls"]
    end

    CANVAS -->|"POST  Bearer token + tenant-id header"| EP
    EP --> AUTH
    AUTH <-->|"JWKS verify"| KC
    AUTH --> CID

    CID -->|"new or scoping turn"| SCOPE
    SCOPE -->|"classify intent"| LLM
    SCOPE -->|"S2"| M1H
    M1H --> CBS
    CBS --> EM
    CBS -->|"OBO token"| KC
    CID --> ASK
    CID --> DOC

    M1H --> PSH
    PSH --> LLM
    PSH --> EVAL
    EVAL --> LLM
    PSH --> PS
    PS --> PG
    PS --> JSW

    JSW -->|"APPROVED + execute trigger"| JEW
    JEW --> EO
    EO --> SE
    SE --> HITL
    SE --> MCPT
    SE --> AGENTS
    AGENTS <-->|"registry lookup"| PG

    EP -.->|"SSE  content chunks\nplanning_complete\nstep_lifecycle\nhitl_awaiting_selection\nexecution_complete"| CANVAS

    style CANVAS fill:#E3F2FD,stroke:#1565C0
    style AUTH fill:#FFF3E0,stroke:#E65100
    style SCOPE fill:#E8EAF6,stroke:#283593
    style M1H fill:#E8EAF6,stroke:#283593
    style PSH fill:#FCE4EC,stroke:#C62828
    style EVAL fill:#FCE4EC,stroke:#C62828
    style PS fill:#E8F5E9,stroke:#2E7D32
    style JSW fill:#E8F5E9,stroke:#2E7D32
    style JEW fill:#E8F5E9,stroke:#2E7D32
    style LLM fill:#FCE4EC,stroke:#C62828
    style EM fill:#E0F7FA,stroke:#00838F
    style KC fill:#D1C4E9,stroke:#4527A0
    style PG fill:#BBDEFB,stroke:#1565C0
    style AGENTS fill:#F3E5F5,stroke:#6A1B9A
    style HITL fill:#FFE0B2,stroke:#E65100
```

---

## 4. Journey Lifecycle — State Machine

```mermaid
stateDiagram-v2
    [*] --> THINKING : create_journey

    THINKING --> PLAN_READY : plan_generated\nLLM produces valid plan + execution_payload
    THINKING --> ERROR : plan_generated with hard errors\nPlanValidator blocks promotion

    ERROR --> THINKING : user requests retry or modify

    PLAN_READY --> APPROVED : user_approves\nUser says approve or execute
    PLAN_READY --> THINKING : user_rejects\nUser says modify or change

    APPROVED --> THINKING : replan\nUser modifies after approval
    APPROVED --> EXECUTING : execute_journey_stream\nStart Temporal JourneyExecutionWorkflow

    EXECUTING --> COMPLETE : All steps succeed
    EXECUTING --> PAUSED : Step fails and abort

    COMPLETE --> LIVE : promoted
    LIVE --> PAUSED : error or manual_pause
    PAUSED --> LIVE : resume
    PAUSED --> THINKING : replan

    state EXECUTING {
        [*] --> pre_flight_check
        pre_flight_check --> step_pending : dep selection valid
        pre_flight_check --> hitl_selection : dependency discrepancy
        hitl_selection --> step_pending : step_selection_signal
        step_pending --> hitl_pre_approval : hitl.approval_mode = pre
        hitl_pre_approval --> step_running : Approved
        hitl_pre_approval --> step_skipped : Rejected or 24h timeout
        step_pending --> step_running : no HITL config
        step_running --> step_completed : Agent returns success
        step_running --> step_failed : Agent returns error
        step_running --> hitl_post_review : hitl.approval_mode = post
        hitl_post_review --> step_completed : Reviewed or 24h timeout
        step_skipped --> [*]
        step_completed --> [*] : Next step
        step_failed --> [*] : Abort or retry
    }
```

---

## 5. Step Execution — 3-Tier Cascade + HITL

```mermaid
flowchart TB
    subgraph "StepExecutor — 3-Tier Cascade"
        START([Step from DAG]) --> RESOLVE[HybridAgentMatcher\nLLM skill inference + A2A capability scoring]
        RESOLVE --> CHECK{Tier resolution?}

        CHECK -->|"Tier 1: mcp_tool assigned\nor MCPToolMatcher match"| T1[Tier 1: MCP Tool\nMCPToolMatcher → registered tool]
        CHECK -->|"Tier 2: A2A agent\nfrom registry"| T2[Tier 2: A2A Agent\nJSON-RPC 2.0 message/send]
        CHECK -->|"Tier 2: HTTP agent\ndirect endpoint"| T2H[Tier 2: HTTP Agent\nDirect REST call]
        CHECK -->|"Tier 3: no agent matched"| T3[Tier 3: LiteLLM Fallback\nAI model executes step]

        T1 --> HITL_CHK
        T2 --> HITL_CHK
        T2H --> HITL_CHK
        T3 --> HITL_CHK

        HITL_CHK{HITL config\non this step?}
        HITL_CHK -->|"No HITL config"| RESULT
        HITL_CHK -->|"approval_mode = pre"| HITL_PRE[Pause before execution\nWait for step_approval_signal\nvia Temporal signal]
        HITL_CHK -->|"approval_mode = post"| RUN_FIRST[Execute step first]

        HITL_PRE -->|"Approved"| RUN_FIRST
        HITL_PRE -->|"Rejected or 24h timeout"| SKIP[Skip step\nmark step_skipped]
        SKIP --> INJECT
        RUN_FIRST --> RESULT
        RESULT -->|"post review configured"| HITL_POST[Pause after execution\nWait for step_approval_signal\n24h timeout auto-continues]
        RESULT -->|"No post review"| INJECT
        HITL_POST --> INJECT

        RESULT[StepResult\noutput + output_data]
        INJECT[Inject output_data into\ndownstream steps as previous_results]
    end

    subgraph "Pre-flight: Step Selection Check"
        SEL_START([Before execution starts]) --> DEP_CHK{All required deps\nselected?}
        DEP_CHK -->|"Yes"| OK[Proceed to DAG execution]
        DEP_CHK -->|"No"| SEL_PAUSE[Emit hitl_awaiting_selection SSE\nWait for step_selection_signal]
        SEL_PAUSE --> OK
    end

    subgraph "HybridAgentMatcher — Matching Logic"
        HM_START[Step description + context] --> LLM_INFER[LLM Stage\nInfer required skills from step]
        LLM_INFER --> A2A_SCORE[A2A Stage\nScore agents by capability matching]
        A2A_SCORE --> SELECT[Select highest-scoring agent\nor fall through to LLM fallback]
    end
```
