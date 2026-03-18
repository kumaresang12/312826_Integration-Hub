# Integration Hub - Complete Request Flow

## End-to-End Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant Hub as Integration Hub
    participant Gateway as Connector Gateway
    participant Policy as OPA Policy Engine
    participant Threat as Threat Validator
    participant Shim as Auth Shim
    participant Vault as Vault Service
    participant Filter as Response Filter
    participant Connector as External Connector

    %% Request Flow
    Client->>Hub: 1. Execute Connector Request
    Note over Hub: Create workflow run
    Hub->>Hub: Audit: HUB_REQUEST
    
    Hub->>Gateway: 2. Route to Gateway
    Note over Gateway: Route request to connector
    Gateway->>Gateway: Audit: GATEWAY_REQUEST
    
    %% Residency Check
    Gateway->>Policy: 3. Check Data Residency
    Note over Policy: Validate tenant region<br/>allowed for connector
    Policy-->>Gateway: Residency: ALLOWED
    Gateway->>Gateway: Audit: RESIDENCY_CHECK
    
    %% Policy Check
    Gateway->>Policy: 4. Check Access Policy
    Note over Policy: Evaluate OPA policy<br/>- Tenant allowed?<br/>- Operation allowed?<br/>- Region compliant?
    Policy-->>Gateway: Policy: ALLOWED
    Gateway->>Gateway: Audit: POLICY_CHECK
    
    %% Threat Validation (Salesforce only)
    alt Salesforce Connector
        Gateway->>Shim: 5. Forward to Auth Shim
        Shim->>Threat: 6. Validate Request Threats
        
        Note over Threat: Multi-Layer Threat Detection
        Threat->>Threat: Check IP Blocklist
        Threat->>Threat: Rate Limiting Check<br/>(100 req/min)
        Threat->>Threat: SQL Injection Detection<br/>(OR 1=1--, UNION, DROP, etc.)
        Threat->>Threat: XSS Detection<br/>(<script>, javascript:, etc.)
        Threat->>Threat: Path Traversal Detection<br/>(../../etc/passwd, etc.)
        Threat->>Threat: Anomaly Detection<br/>(Behavioral baselines)
        Threat->>Threat: Payload Size Check<br/>(>10MB blocked)
        Threat->>Threat: Calculate Threat Score (0-100)
        
        alt Threat Detected (Score >= 70)
            Threat->>Threat: Audit: POLICY_EVALUATION (BLOCKED)
            Threat-->>Shim: ❌ BLOCKED: High threat score
            Shim-->>Gateway: ❌ Security validation failed
            Gateway-->>Hub: ❌ Request blocked
            Hub-->>Client: ❌ Error: Security validation failed
        else Threat Score < 70
            Threat->>Threat: Audit: POLICY_EVALUATION (SUCCESS)
            Threat-->>Shim: ✅ Validation passed
        end
    else Other Connectors
        Gateway->>Shim: 5. Forward to Auth Shim
        Note over Shim: No threat validation<br/>(POC for Salesforce only)
    end
    
    %% Token Exchange
    Shim->>Vault: 7. Request Credentials
    Note over Vault: Retrieve connector<br/>credentials securely
    Vault-->>Shim: Encrypted credentials
    Shim->>Shim: Audit: SECRET_ACCESS
    
    Shim->>Shim: 8. Generate Token
    Note over Shim: Multi-Strategy Token Exchange<br/>- OAuth 2.0 Password (Salesforce)<br/>- API Key (ServiceNow)<br/>- OAuth JWT Bearer (Zendesk)
    Shim->>Shim: Audit: SHIM_TOKEN_EXCHANGE
    
    Shim->>Shim: 9. Prepare Connector Request
    Note over Shim: ⚠️ CRITICAL: Only token included<br/>Raw credentials NEVER exposed
    Shim->>Shim: Audit: SHIM_REQUEST
    
    %% Connector Invocation
    Shim->>Connector: 10. Invoke with Token Only
    Note over Connector: Receives:<br/>✅ Access Token<br/>✅ Token Type<br/>✅ Instance URL<br/>❌ NO Raw Credentials<br/>❌ NO API Keys<br/>❌ NO JWT Assertions
    Connector->>Connector: Audit: CONNECTOR_REQUEST
    
    Connector->>Connector: 11. Execute Operation
    Note over Connector: Process business logic<br/>Query data, create records, etc.
    
    Connector-->>Shim: 12. Raw Response (with PII)
    Connector->>Connector: Audit: CONNECTOR_RESPONSE
    
    %% Response Filtering
    Shim->>Filter: 13. Filter Response
    Note over Filter: Configuration-Driven PII Filtering
    Filter->>Filter: Detect Email Patterns<br/>(john@example.com → ***@***.com)
    Filter->>Filter: Detect Phone Patterns<br/>(555-123-4567 → XXX-XXX-XXXX)
    Filter->>Filter: Detect SSN Patterns<br/>(123-45-6789 → XXX-XX-XXXX)
    Filter->>Filter: Redact Sensitive Fields<br/>(Phone, Email → [REDACTED])
    Filter->>Filter: Apply Connector-Specific Rules<br/>(from filtering_rules.json)
    
    Filter-->>Shim: Filtered Response + Redaction Summary
    Shim->>Shim: Audit: SHIM_FILTER_APPLIED
    Shim->>Shim: Audit: SHIM_RESPONSE
    
    %% Response Flow
    Shim-->>Gateway: 14. Filtered Response
    Gateway->>Gateway: Audit: GATEWAY_RESPONSE
    
    Gateway-->>Hub: 15. Final Response
    Hub->>Hub: Audit: HUB_RESPONSE
    
    Hub-->>Client: 16. Filtered Data (PII Protected)
    
    %% Summary Box
    Note over Client,Connector: ✅ Complete Flow Summary<br/>• 12-14 Audit Events Emitted<br/>• Zero Secret Leakage<br/>• PII Automatically Filtered<br/>• Threat Detection (Salesforce)<br/>• Policy Enforcement<br/>• Data Residency Compliance
```

## Threat Validation Detail (Salesforce Only)

```mermaid
flowchart TD
    Start([Request Arrives]) --> IPCheck{IP Blocked?}
    
    IPCheck -->|Yes| Block1[❌ Block: IP Banned]
    IPCheck -->|No| RateLimit{Rate Limit<br/>Check}
    
    RateLimit -->|>100 req/min| Block2[❌ Block: Rate Limit<br/>Ban IP 15 min]
    RateLimit -->|OK| SQLCheck{SQL Injection<br/>Detected?}
    
    SQLCheck -->|Yes Score>=50| Block3[❌ Block: SQL Injection<br/>Ban IP 30 min]
    SQLCheck -->|No or Score<50| XSSCheck{XSS Attack<br/>Detected?}
    
    XSSCheck -->|Yes Score>=50| Block4[❌ Block: XSS Attack]
    XSSCheck -->|No or Score<50| PathCheck{Path Traversal<br/>Detected?}
    
    PathCheck -->|Yes Score>=50| Block5[❌ Block: Path Traversal]
    PathCheck -->|No or Score<50| AnomalyCheck{Anomalous<br/>Behavior?}
    
    AnomalyCheck -->|Yes| AddScore1[+20 Threat Score]
    AnomalyCheck -->|No| SizeCheck{Payload Size<br/>>10MB?}
    
    AddScore1 --> SizeCheck
    
    SizeCheck -->|Yes| Block6[❌ Block: Oversized Payload]
    SizeCheck -->|No| TotalScore{Total Threat<br/>Score?}
    
    TotalScore -->|>=70| Block7[❌ Block: High Risk]
    TotalScore -->|40-69| Monitor[⚠️ Allow with Monitoring]
    TotalScore -->|0-39| Allow[✅ Allow: Low Risk]
    
    Block1 --> AuditBlock[Audit: POLICY_EVALUATION<br/>Status: BLOCKED]
    Block2 --> AuditBlock
    Block3 --> AuditBlock
    Block4 --> AuditBlock
    Block5 --> AuditBlock
    Block6 --> AuditBlock
    Block7 --> AuditBlock
    
    Monitor --> AuditMonitor[Audit: POLICY_EVALUATION<br/>Status: MONITORING]
    Allow --> AuditAllow[Audit: POLICY_EVALUATION<br/>Status: SUCCESS]
    
    AuditBlock --> End1([Request Rejected])
    AuditMonitor --> Proceed([Continue to Token Exchange])
    AuditAllow --> Proceed
    
    style Block1 fill:#f66,stroke:#333,stroke-width:2px
    style Block2 fill:#f66,stroke:#333,stroke-width:2px
    style Block3 fill:#f66,stroke:#333,stroke-width:2px
    style Block4 fill:#f66,stroke:#333,stroke-width:2px
    style Block5 fill:#f66,stroke:#333,stroke-width:2px
    style Block6 fill:#f66,stroke:#333,stroke-width:2px
    style Block7 fill:#f66,stroke:#333,stroke-width:2px
    style Monitor fill:#fa0,stroke:#333,stroke-width:2px
    style Allow fill:#6f6,stroke:#333,stroke-width:2px
```

## PII Filtering Detail

```mermaid
flowchart TD
    Response([Raw Connector Response]) --> LoadConfig[Load Filtering Rules<br/>filtering_rules.json]
    
    LoadConfig --> PatternScan[Scan for PII Patterns]
    
    PatternScan --> EmailCheck{Email Pattern<br/>Found?}
    EmailCheck -->|Yes| EmailMask[Mask Email<br/>john@example.com<br/>→ ***@***.com]
    EmailCheck -->|No| PhoneCheck
    EmailMask --> PhoneCheck
    
    PhoneCheck{Phone Pattern<br/>Found?}
    PhoneCheck -->|Yes| PhoneMask[Mask Phone<br/>555-123-4567<br/>→ XXX-XXX-XXXX]
    PhoneCheck -->|No| SSNCheck
    PhoneMask --> SSNCheck
    
    SSNCheck{SSN Pattern<br/>Found?}
    SSNCheck -->|Yes| SSNMask[Mask SSN<br/>123-45-6789<br/>→ XXX-XX-XXXX]
    SSNCheck -->|No| FieldCheck
    SSNMask --> FieldCheck
    
    FieldCheck{Sensitive Field<br/>Name?}
    FieldCheck -->|Yes| FieldRedact[Redact Field<br/>Phone/Email/SSN<br/>→ [REDACTED]]
    FieldCheck -->|No| CustomRules
    FieldRedact --> CustomRules
    
    CustomRules[Apply Connector-Specific Rules] --> Summary[Generate Redaction Summary]
    
    Summary --> AuditFilter[Audit: SHIM_FILTER_APPLIED<br/>- Fields Redacted<br/>- PII Detected<br/>- Patterns Matched]
    
    AuditFilter --> Filtered([Filtered Response])
    
    style EmailMask fill:#6cf,stroke:#333,stroke-width:2px
    style PhoneMask fill:#6cf,stroke:#333,stroke-width:2px
    style SSNMask fill:#6cf,stroke:#333,stroke-width:2px
    style FieldRedact fill:#6cf,stroke:#333,stroke-width:2px
    style Filtered fill:#6f6,stroke:#333,stroke-width:2px
```

## Authentication Strategy Decision

```mermaid
flowchart TD
    Start([Token Exchange Required]) --> LoadConfig[Load Auth Config<br/>connectors.json]
    
    LoadConfig --> Strategy{Auth Strategy?}
    
    Strategy -->|oauth_password| SF[Salesforce Flow]
    Strategy -->|api_key| SN[ServiceNow Flow]
    Strategy -->|oauth_jwt| ZD[Zendesk Flow]
    
    SF --> SF1[Get Credentials from Vault]
    SF1 --> SF2[Call OAuth Token Endpoint<br/>with Password Grant]
    SF2 --> SF3[Receive Access Token<br/>+ Instance URL]
    SF3 --> TokenReady
    
    SN --> SN1[Get API Key from Vault]
    SN1 --> SN2[Wrap API Key as Token]
    SN2 --> SN3[Add Custom Header Config<br/>X-ServiceNow-API-Key]
    SN3 --> TokenReady
    
    ZD --> ZD1[Get JWT Signing Key from Vault]
    ZD1 --> ZD2[Generate JWT Assertion<br/>- Unique JTI<br/>- Expiry<br/>- Subdomain]
    ZD2 --> ZD3[Exchange JWT for Access Token]
    ZD3 --> TokenReady
    
    TokenReady([Token Ready]) --> Prepare[Prepare Connector Request]
    
    Prepare --> Include[✅ Include in Request:<br/>• Access Token<br/>• Token Type<br/>• Instance URL/Subdomain]
    
    Include --> Exclude[❌ Exclude from Request:<br/>• Raw Credentials<br/>• API Keys<br/>• JWT Assertions<br/>• Passwords]
    
    Exclude --> AuditToken[Audit: SHIM_TOKEN_EXCHANGE<br/>- Token Hash<br/>- Strategy Used<br/>- TTL]
    
    AuditToken --> Send([Send to Connector])
    
    style SF fill:#9cf,stroke:#333,stroke-width:2px
    style SN fill:#fc9,stroke:#333,stroke-width:2px
    style ZD fill:#cf9,stroke:#333,stroke-width:2px
    style Include fill:#6f6,stroke:#333,stroke-width:2px
    style Exclude fill:#f66,stroke:#333,stroke-width:2px
```

## Event Flow Summary

```mermaid
gantt
    title Audit Event Timeline
    dateFormat X
    axisFormat %L ms
    
    section Hub
    HUB_REQUEST           :0, 10
    HUB_RESPONSE          :280, 10
    
    section Gateway
    GATEWAY_REQUEST       :10, 10
    RESIDENCY_CHECK       :20, 15
    POLICY_CHECK          :35, 20
    GATEWAY_RESPONSE      :270, 10
    
    section Threat Validation
    POLICY_EVALUATION     :55, 30
    
    section Shim
    SECRET_ACCESS         :85, 10
    SHIM_TOKEN_EXCHANGE   :95, 20
    SHIM_REQUEST          :115, 10
    SHIM_FILTER_APPLIED   :240, 20
    SHIM_RESPONSE         :260, 10
    
    section Connector
    CONNECTOR_REQUEST     :125, 10
    CONNECTOR_RESPONSE    :230, 10
```

## Key Security Checkpoints

| Checkpoint | Component | Purpose | Action on Failure |
|------------|-----------|---------|-------------------|
| **1. Data Residency** | OPA Policy | Validate tenant region allowed | Block request |
| **2. Access Policy** | OPA Policy | Check tenant/operation/region allowlist | Block request |
| **3. IP Blocklist** | Threat Validator | Check if IP previously blocked | Block request (score 100) |
| **4. Rate Limiting** | Threat Validator | Enforce 100 req/min limit | Block + Ban IP 15 min |
| **5. SQL Injection** | Threat Validator | Detect malicious SQL patterns | Block + Ban IP 30 min (if score >= 50) |
| **6. XSS Detection** | Threat Validator | Detect script injection | Block (if score >= 50) |
| **7. Path Traversal** | Threat Validator | Detect file access attempts | Block (if score >= 50) |
| **8. Anomaly Detection** | Threat Validator | Behavioral analysis | Add to threat score |
| **9. Payload Size** | Threat Validator | Check payload <= 10MB | Block (if >= 10MB) |
| **10. Threat Score** | Threat Validator | Total risk assessment | Block if >= 70 |
| **11. Token Generation** | Auth Shim | Multi-strategy token exchange | Return error |
| **12. PII Filtering** | Response Filter | Detect and mask sensitive data | Log patterns found |

## Threat Score Calculation

```
Total Threat Score = 
    Rate Limit Score (0-50) +
    SQL Injection Score (0-80) +
    XSS Score (0-70) +
    Path Traversal Score (0-75) +
    Anomaly Score (0-35) +
    Payload Size Score (0-60)

Action Based on Score:
- 0-9:    NONE     - Allow, minimal logging
- 10-29:  LOW      - Allow, normal logging
- 30-49:  MEDIUM   - Allow with monitoring
- 50-69:  HIGH     - Allow with alert
- 70+:    CRITICAL - Block request
```

## Configuration Files

| File | Purpose | Content |
|------|---------|---------|
| `config/connectors.json` | Auth strategies | Per-connector: auth_strategy, token_endpoint, token_ttl |
| `config/filtering_rules.json` | PII filtering | Per-connector: sensitive_fields, pii_patterns, actions |
| `config/jwks.json` | JWT signing | Private keys for JWT assertion generation (Zendesk) |
| `policy/policy.rego` | OPA policies | Deny-by-default access control rules |

## Test Output

After running tests, audit events are exported to:

```
tests/output/
├── all_events.json           # All events in chronological order
├── statistics.json           # Event counts and summary
├── by_event_type/           # Events grouped by type
│   ├── hub_request.json
│   ├── gateway_request.json
│   ├── policy_check.json
│   ├── policy_evaluation.json  # Threat validation events
│   ├── shim_token_exchange.json
│   ├── connector_request.json
│   ├── shim_filter_applied.json
│   └── ...
└── traces/                  # Events grouped by trace_id
    └── trace-{uuid}.json
```

Each event contains:
- `event_id`: Unique identifier
- `event_type`: Type of event (e.g., POLICY_EVALUATION)
- `timestamp`: ISO 8601 timestamp
- `tenant_id`: Tenant identifier
- `region`: Data center region
- `trace_id`: Distributed trace ID
- `component`: Component that emitted event
- `action`: Specific action taken
- `metadata`: Additional context (threat scores, patterns detected, etc.)
- `status`: success/blocked/failed

---

**Note**: This architecture ensures:
- ✅ Zero credential exposure to connectors
- ✅ Automatic PII filtering on all responses
- ✅ Complete audit trail (12-14 events per request)
- ✅ Threat detection and prevention (Salesforce POC)
- ✅ Policy enforcement at multiple layers
- ✅ Data residency compliance
