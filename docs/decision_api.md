# Decision API + OPA Authorization for Integration Hub (IH): 06 July 2026

## Purpose

This document explains:

- How IH authentication and authorization works with Decision API and OPA
- How IH builds the authorization input payload (endpoint, method, mode)
- Which IH APIs are allowed or denied for Viewer and Manager roles

It is based on the current IH implementation and existing project docs.

## High-level Architecture

```mermaid
flowchart LR
    A[Client with Bearer JWT] --> B[Integration Hub FastAPI]
    B --> C[Token validation via Keycloak JWKS]
    C --> D[Resolve realm and user]
    D --> E[Resolve mode ask or agent]
    E --> F[Decision API /v1/policies/decide]
    F --> G[OPA policy evaluation]
    G --> H{decision}
    H -->|allow| I[IH endpoint executes]
    H -->|deny| J[HTTP 403 Access denied]
```

## End-to-end Request Flow

1. Client calls an IH endpoint with Authorization Bearer token.
2. IH validates JWT signature, audience, issuer, and expiry.
3. IH resolves identity fields (realm_id and user_id).
4. IH derives mode for policy input:
   - Chat endpoints: ask or agent
   - All other endpoints: ask
5. IH calls Decision API with endpoint, verb, and mode.
6. Decision API evaluates policy in OPA and returns allow or deny.
7. IH enforces response:
   - allow -> continue
   - deny -> return 403

## How IH Builds Decision API Input

IH sends a POST request to:

- DECISION_API_URL + /v1/policies/decide

With payload shape:

```json
{
  "data": {
    "api": {
      "uri": "/v1/chat/completions/stream",
      "verb": "POST"
    },
    "metadata": {
      "agentMode": "ask"
    },
    "resource": {
      "name": "integration-hub",
      "action": "access",
      "mode": "ask"
    }
  }
}
```

Headers sent by IH:

- Authorization: Bearer <incoming-user-token>
- x-trace-id: trace id
- x-request-id: request id

## Mode Resolution Rules in IH

### Chat APIs

For POST /v1/chat/completions and POST /v1/chat/completions/stream:

- ask_mode=true -> mode=ask
- agentic_mode=true -> mode=agent
- agentic_mode=false -> mode=ask
- If both are absent, IH classifies intent:
  - general intent -> mode=ask
  - journey intent -> mode=agent
- If parsing/classification fails, IH falls back to mode=ask

### All Non-chat APIs

IH sends mode=ask.

## OPA Policy Intent (Viewer vs Manager)

Current IH code clearly enforces mode-aware authorization and contains this design rule:

- Viewer should be allowed in ask mode
- Viewer should be denied in agent mode

Manager role is expected to be allowed for both ask and agent modes by Decision API policy.

Note:
- The final allow/deny decision is controlled by Decision API policy (OPA), not hardcoded in IH.
- If policy changes in Decision API, behavior changes without IH code changes.

## API Authorization Matrix (Viewer vs Manager)

Assumption used for this matrix:

- Viewer: allow ask, deny agent
- Manager: allow ask and agent

### 1) Chat APIs (mode-sensitive)

| API | Method | Mode | Viewer | Manager |
|---|---|---|---|---|
| /v1/chat/completions | POST | ask | Allow | Allow |
| /v1/chat/completions | POST | agent | Deny | Allow |
| /v1/chat/completions/stream | POST | ask | Allow | Allow |
| /v1/chat/completions/stream | POST | agent | Deny | Allow |

### 2) Core IH APIs (non-chat, sent as ask)

| API | Method | Mode Sent | Viewer | Manager |
|---|---|---|---|---|
| / | GET | ask | Allow | Allow |
| /health | GET | ask | Allow | Allow |
| /v1/models | GET | ask | Allow | Allow |
| /v1/agents | GET | ask | Allow | Allow |
| /v1/agents/{agent_id} | GET | ask | Allow | Allow |
| /v1/agents | POST | ask | Allow | Allow |
| /v1/agents/{agent_id} | PATCH | ask | Allow | Allow |
| /v1/agents/{agent_id} | DELETE | ask | Allow | Allow |

### 3) Execution Service APIs mounted in IH (non-chat, sent as ask)

| API | Method | Mode Sent | Viewer | Manager |
|---|---|---|---|---|
| /execution/health | GET | ask | Allow | Allow |
| /v1/journeys | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id} | GET | ask | Allow | Allow |
| /v1/journeys/{journey_id}/payload | GET | ask | Allow | Allow |
| /v1/journeys/{journey_id} | PATCH | ask | Allow | Allow |
| /v1/journeys/{journey_id} | DELETE | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/attach | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/approve | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/reject | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/replan | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/thinking-state | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/indicative-context | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/plan/complete | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/execute/stream | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/stream | GET | ask | Allow | Allow |
| /v1/journeys/{journey_id}/input | POST | ask | Allow | Allow |
| /v1/journeys/{journey_id}/context | GET | ask | Allow | Allow |

## Fail-safe and Environment Behavior

- If DECISION_API_ENABLED=true and DECISION_API_URL is missing -> deny.
- If Decision API call fails/timeouts/errors -> deny.
- If DECISION_API_ENABLED=false -> decision check bypassed (allow from IH side).
- Missing or invalid bearer token is rejected before decision call (401).

## Quick Validation Checklist

1. Set DECISION_API_ENABLED=true.
2. Set DECISION_API_URL to active Decision API service.
3. Test Viewer token:
   - Chat ask mode should pass.
   - Chat agent mode should fail with 403.
4. Test Manager token:
   - Both ask and agent mode should pass.
5. Test Decision API outage:
   - Requests should fail closed (deny).

