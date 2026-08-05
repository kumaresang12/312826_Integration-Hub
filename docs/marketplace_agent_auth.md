# Marketplace Agent Authentication

This document describes how Integration Hub registers and executes agents sourced from the ** Marketplace**. It covers the two independently-operated services involved — the **Registration / Manifest-Transformer service** and the **Execution service** — and explains the design decisions taken to keep them self-contained.

---

## Background and Problem

Marketplace agents carry a `contributionId` (UUID) that identifies the agent in the Marketplace. Their real credentials — bearer tokens, API keys, or OAuth client secrets — are **not stored** in the Integration Hub agent registry. They live only in the Marketplace's secrets vault.

This creates two distinct challenges:

| Phase | Challenge |
|---|---|
| **Registration** | Fetching the agent card (A2A spec) requires a live authenticated call to the agent's card URL, using the caller's identity. |
| **Execution** | Each outbound call to the agent requires a valid `Authorization` header resolved on-the-fly from the Marketplace secrets API. |

Both services use the caller's **bearer token** (the `Authorization` header from the incoming request) as the starting point for an **on-behalf-of (OBO) token exchange** (RFC 8693) against Keycloak, producing a marketplace-scoped token that can access the Marketplace secrets API.

---

## Architecture Overview

```
                ┌─────────────────────────────────────┐
                │     Client (Canvas / API caller)     │
                │   Authorization: Bearer <caller-JWT>  │
                └────────────┬────────────────────────┘
                             │
              ┌──────────────▼──────────────────────────────────┐
              │  Registration Service                            │
              │  (reinvention_ai_integration_hub)               │
              │                                                  │
              │  manifest_transformer.transform_marketplace_     │
              │  manifest()                                      │
              │    ├─ OBO token exchange (Keycloak)              │
              │    ├─ fetchSecretDetails (Marketplace GraphQL)   │
              │    ├─ Fetch authenticated agent card             │
              │    └─ Store: marketplace_info + minimal auth     │
              │             stub in registry (NO credentials)    │
              └──────────────────────────────────────────────────┘

              ┌──────────────────────────────────────────────────┐
              │  Execution Service                               │
              │  (execution_service)                             │
              │                                                  │
              │  execute_journey_stream endpoint                 │
              │    └─ token → Redis (keyed by execution_id, TTL) │
              │                                                  │
              │  Temporal Workflow → Activity → AgentExecutor   │
              │    ├─ Fetch token from Redis by execution_id     │
              │    ├─ OBO token exchange (Keycloak) — standalone │
              │    ├─ fetchSecretDetails (Marketplace GraphQL)   │
              │    └─ Inject Authorization header into agent call│
              └──────────────────────────────────────────────────┘
```

> **Independence rule**: The two services are fully self-contained. The execution service does **not** import from the registration/integration-hub code. Auth plumbing is duplicated by design.

---

## Part 1 — Agent Registration

### Entry point

`src/reinvention_ai_integration_hub/services/manifest_transformer.py`  
Function: `transform_marketplace_manifest(manifest, tenant_id, subject_token)`

### What the manifest must contain

| Field | Required | Description |
|---|---|---|
| `contributionId` | Yes | UUID identifying the agent in the Marketplace |
| `assetName` | Yes | Display name |
| `agentdetails.url` | Yes | Base invocation URL |
| `authType` | No | One of: `oauth`, `oauth2`, `bearerToken`, `jwt`, `apiKey`, `none` |
| `agentcarddetails.agentAsA2A.enabled` | No | Set `true` to fetch an A2A agent card on registration |
| `agentcarddetails.agentAsA2A.server.agent_card_path_url` | Conditional | Required when `agentAsA2A.enabled = true` |
| `agentcarddetails.agentAsA2A.server.authentication.enabled` | No | `true` = fetch card with auth token |

### Registration flow

```
1. _validate_marketplace_manifest()      Validate required fields; reject bad UUIDs / asset types.

2. _validate_and_normalize_base_url()    SSRF protection: resolve hostname, reject private IPs.

3. _fetch_agent_card()                   If agentAsA2A.enabled:
                                           a. _get_marketplace_access_token()
                                              └─ OBO token exchange (caller-JWT → marketplace-scoped token)
                                           b. _fetch_secret_details(contributionId, marketplace-token)
                                              └─ GraphQL: fetchSecretDetails
                                           c. _resolve_agent_auth_token()
                                              ├─ OAuth → client_credentials POST → bearer token
                                              └─ JWT / API Key → secret["token"]
                                           d. GET agent_card_path_url with Authorization header

4. _build_skills()                       Map agent card skills + usecases (LLM-assisted when card has skills).

5. _build_runtime()                      Build http_config with:
                                           - auth: {"type": "<mapped-auth-type>"}  ← type only, NO credentials
                                           - base_url, execute_path, agent_card_path
                                           - headers, timeout

6. _build_marketplace_info()             Capture: contribution_id, auth_type, a2a_compliant, publisher, etc.

7. AgentRegistryCreate stored in DB      Fields:
                                           - runtime.http_config.auth → {"type": "jwt|api_key|none"}
                                           - marketplace_info → full info dict including contribution_id + auth_type
                                           - agent_card → fetched A2A card (or synthesised from manifest)
```

### auth_type mapping

| Manifest `authType` value | Stored `http_config.auth.type` |
|---|---|
| `oauth`, `oauth2` | `jwt` |
| `bearerToken`, `bearer_token`, `bearer`, `jwt` | `jwt` |
| `apiKey`, `api_key` | `api_key` |
| `azure`, `azure_ai_foundry`, `entra`, `entra_id`, `azure_ad` | `azure_ad` |
| `gcp`, `vertex_ai`, `vertexai`, `vertex`, `google_service_account`, `gcp_service_account` | `gcp_service_account` |
| `aws_sigv4`, `aws_iam`, `sigv4`, `iam` | `sigv4` |
| `none` or absent | `none` |

### Cloud runtime auth types (dynamic multi-runtime support)

Beyond marketplace OBO flows, the execution service resolves auth for cloud
agent runtimes directly from the agent's `runtime.http_config.auth` block. These
credentials are **static** and stored in the registry (not fetched via the
marketplace OBO exchange).

| `auth.type` | Runtime | Mechanism | Header model |
|---|---|---|---|
| `azure_ad` | Azure AI Foundry | Entra ID client-credentials OAuth2 → bearer token | `Authorization: Bearer <token>` (pre-resolved) |
| `gcp_service_account` | Vertex AI / GCP | Service-account key → OAuth2 access token (`google-auth`) | `Authorization: Bearer <token>` (pre-resolved) |
| `sigv4` | AWS Bedrock AgentCore | AWS Signature V4 request signing (`botocore`) | Signed per-request at call site (**not** a static header) |

**`azure_ad` config fields:**

```json
{
  "type": "azure_ad",
  "tenant_id": "<entra-tenant-id>",
  "client_id": "<app-client-id>",
  "client_secret": "<app-client-secret>",
  "scope": "https://ai.azure.com/.default"   // optional, defaults shown
}
```

**`gcp_service_account` config fields:**

```json
{
  "type": "gcp_service_account",
  "service_account_info": { /* full SA key JSON as an object */ },
  // OR: "service_account_json": "<SA key JSON as a string>",
  "scopes": "https://www.googleapis.com/auth/cloud-platform"  // optional; string or list
}
```

**`sigv4` config fields:**

```json
{
  "type": "sigv4",
  "region": "eu-central-1",
  "service": "bedrock-agentcore",   // optional, default: bedrock-agentcore
  "access_key_id": "<AWS_ACCESS_KEY_ID>",
  "secret_access_key": "<AWS_SECRET_ACCESS_KEY>",
  "session_token": ""               // optional, for temporary credentials
}
```

> **SigV4 limitation:** Signature V4 signs the exact request body, so the body
> must be serialized and transmitted verbatim. Only `application/json` and
> `application/x-www-form-urlencoded` bodies are supported. **`multipart/form-data`
> bodies cannot be signed** — such requests are sent unsigned with a logged
> warning. Because the signature is request-aware, `sigv4` does **not** produce a
> static `Authorization` header from `resolve_auth_headers` (which returns `{}`);
> instead the request is signed at the call site after it is fully built, for both
> HTTP-direct and A2A JSON-RPC dispatch.

### What is stored vs. what is NOT


```
Stored in registry (safe to persist):
  runtime.http_config.auth = {"type": "jwt"}   ← type only, no token
  marketplace_info = {
      "contribution_id": "b548f7d7-...",
      "auth_type": "jwt",
      "contribution_type": "Deployed",
      "publisher": "SynOps I2P Team",
      "a2a_compliant": true,
      ...
  }

NOT stored (credentials resolved fresh at execution time):
  - bearer tokens
  - API keys
  - OAuth client secrets / token endpoints
```

---

## Part 2 — Agent Execution

### Entry point

`src/execution_service/routers/execute.py`  
Endpoint: `POST /v1/journeys/{journey_id}/execute/stream`

### Key files

| File | Role |
|---|---|
| `src/execution_service/executor/marketplace_auth.py` | Standalone auth resolver (OBO exchange, secret fetch, token cache) |
| `src/execution_service/executor/caller_token_store.py` | Redis-backed ephemeral store for the caller JWT |
| `src/execution_service/executor/models.py` | `ResolvedAgent.marketplace_info`, `StepContext.caller_token` |
| `src/execution_service/core/temporal_client.py` | Stores caller token in Redis on execution start |
| `src/execution_service/executor/temporal/workflow.py` | No longer carries the token (removed from workflow args) |
| `src/execution_service/executor/temporal/activities.py` | Passes `execution_id` to `StepContext` |
| `src/execution_service/executor/activity.py` | `_resolve_marketplace_auth_headers()` — fetches token from Redis and applies auth |

### Execution flow

```
1. HTTP request arrives
   Authorization: Bearer <caller-JWT>
   token_claims.token_str = <caller-JWT>

2. temporal_client.start_execution(caller_token=<caller-JWT>)
   └─ execution_id generated (e.g. "exec-a1b2c3d4e5f6")
   └─ caller_token stored in Redis:
        key:   exec:caller_token:<execution_id>
        value: <caller-JWT>
        TTL:   CALLER_TOKEN_TTL_SECONDS (default 3600 s)
   └─ execution_id (not the token) passed into Temporal workflow args

3. Temporal Workflow runs (workflow.py)
   └─ execution_id present in durable history — not the JWT
   └─ No caller_token in workflow args or step dicts

4. Temporal Activity executes each step (activities.py)
   └─ StepContext built with execution_id, agent (with marketplace_info)

5. AgentExecutor calls the agent (activity.py)
   _resolve_marketplace_auth_headers(context):
     a. Check agent.marketplace_info.contribution_id → skip if absent
     b. map_auth_type(auth_type) == "none" → skip
     c. Fetch token from Redis: get_caller_token(execution_id)
     d. marketplace_auth.resolve_marketplace_auth_headers(marketplace_info, caller_token):
          i.  get_marketplace_access_token(caller_token)
                └─ OBO exchange: caller-JWT → marketplace-scoped token (Keycloak)
          ii. fetch_secret_details(contribution_id, marketplace-token)
                └─ POST MARKETPLACE_API_URL  GraphQL: fetchSecretDetails
          iii. auth_type == "oauth" → fetch_oauth_token_inline(secret)
                                        └─ client_credentials POST → bearer token
               jwt / bearerToken     → secret["token"]  → "Bearer <token>"
               apiKey                → secret["token"]  → raw (no "Bearer " prefix)
          iv. Result cached in memory: _token_cache[contribution_id] = (token, ts)
                TTL: _DEFAULT_TOKEN_TTL_SECONDS = 3000 s (50 min)
     e. headers.update({"Authorization": "<resolved-token>"})
        → applied to BOTH Direct API and A2A agent calls

6. On auth failure → step fails with a clear error message
   (never silently calls the agent unauthenticated)
```

### Why the caller JWT is NOT in Temporal history

Temporal persists every workflow argument and signal in its durable event store (used for replay/HITL-resume). A live bearer token in that store would:

- Be readable by anyone with access to Temporal UI or the underlying database.
- Outlive its expiry but remain on record (retention period = weeks/months).

The fix stores the JWT in **Redis** (ephemeral, TTL-bounded) and passes only the non-secret `execution_id` through workflow arguments. The token auto-expires from Redis when the TTL elapses, regardless of whether the execution completes.

### Token caching layers

| Layer | Key | TTL | Scope |
|---|---|---|---|
| Redis (caller JWT) | `exec:caller_token:<execution_id>` | `CALLER_TOKEN_TTL_SECONDS` (default 3600 s) | Cross-pod, ephemeral |
| Process-local dict (resolved agent token) | `contribution_id` | `_DEFAULT_TOKEN_TTL_SECONDS` (3000 s) | Per-pod, in-memory |

The process-local cache avoids a round-trip to the Marketplace secrets API on every step of the same journey when multiple steps use the same marketplace agent.

---

## Configuration

All values are read from environment variables. Required for marketplace auth:

| Variable | Default | Description |
|---|---|---|
| `MARKETPLACE_API_URL` | *(required)* | Marketplace GraphQL endpoint for `fetchSecretDetails` |
| `MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE` | `marketplace-backend-core` | Keycloak OBO audience for the marketplace token |
| `KEYCLOAK_URL` | `https://reinventionai-sandbox.accenture.com/keycloak` | Keycloak base URL |
| `KEYCLOAK_REALM` | `eng-sandbox1` | Keycloak realm |
| `KEYCLOAK_CLIENT_ID` | `canvas-backend-core` | Service client ID for OBO exchange |
| `KEYCLOAK_CLIENT_SECRET` | *(required)* | Service client secret for OBO exchange |
| `REDIS_URL` | `redis://redis:6379/0` | Redis instance shared across pods |
| `CALLER_TOKEN_TTL_SECONDS` | `3600` | TTL for the ephemeral caller-JWT Redis entry |

All configmap keys are declared in `k8s/configmap.yml`; `KEYCLOAK_CLIENT_SECRET` is in `k8s/secret.yml`. The deployment loads both via `envFrom`.

---

## OBO Token Exchange (Keycloak RFC 8693)

Both services use the same token-exchange protocol. The execution service duplicates it in `marketplace_auth._exchange_token()` to remain standalone:

```
POST {KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:token-exchange
client_id={KEYCLOAK_CLIENT_ID}
client_secret={KEYCLOAK_CLIENT_SECRET}
subject_token={caller-JWT}
subject_token_type=urn:ietf:params:oauth:token-type:access_token
requested_token_type=urn:ietf:params:oauth:token-type:access_token
audience=marketplace-backend-core
```

Response: `{ "access_token": "<marketplace-scoped-token>" }`

---

## Secret Shape by Auth Type

The `fetchSecretDetails` GraphQL response `data` field contains a JSON object whose shape depends on the agent's `authType`:

| Auth type | Secret shape | Resolution |
|---|---|---|
| `jwt`, `bearerToken`, `bearer` | `{"token": "<bearer-token>"}` | Use `token` directly → `Authorization: Bearer <token>` |
| `apiKey` | `{"token": "<api-key>"}` | Use `token` directly → `Authorization: <token>` (no Bearer prefix) |
| `oauth`, `oauth2` | `{"client_id", "client_secret", "token_endpoint", "client_scope"}` | client_credentials POST → `Authorization: Bearer <access-token>` |

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| `MARKETPLACE_API_URL` not set | `ValueError` raised — registration or step fails immediately |
| `KEYCLOAK_CLIENT_SECRET` not set | `ValueError` raised — OBO exchange cannot proceed |
| OBO exchange fails (Keycloak error) | HTTP error propagated — step fails with auth error |
| `fetchSecretDetails` returns `success: false` | `ValueError` with the API's message |
| Secret missing expected `token` field | `ValueError` with auth type in message |
| Redis unavailable (execution start) | Warning logged, execution proceeds — step fails later with auth error if marketplace agent reached |
| Redis key expired / missing at step time | `get_caller_token` returns `None` → `resolve_marketplace_auth_headers` raises `ValueError` — step fails clearly |
| `contribution_id` is not a valid UUID | `ValueError` before any network call (injection protection) |
| Agent has no `contribution_id` | Auth skipped entirely (non-marketplace agent) |
| Agent `auth_type` is `none` | Auth skipped (public agent) |

---

## Module Boundaries

```
reinvention_ai_integration_hub/          ← Registration service
  services/manifest_transformer.py         OBO exchange, secret fetch, agent-card fetch
  auth/keycloak.py                          exchange_token() — used by manifest_transformer

execution_service/                        ← Execution service (standalone)
  executor/marketplace_auth.py              Standalone: OBO exchange, secret fetch, auth headers
  executor/caller_token_store.py            Redis ephemeral JWT store (keyed by execution_id)
  executor/models.py                        ResolvedAgent.marketplace_info, StepContext.caller_token
  core/temporal_client.py                   Stores JWT in Redis on execution start
  executor/temporal/workflow.py             Passes execution_id only (no JWT in history)
  executor/temporal/activities.py           Builds StepContext with execution_id
  executor/activity.py                      _resolve_marketplace_auth_headers() — apply at call sites
```

> `execution_service` has **no import dependency** on `reinvention_ai_integration_hub` feature code.  
> The `sys.path` injection in `activity.py` exposes only shared infrastructure modules (`core.mcp_connector`, `models.*`, etc.) — not the marketplace auth or manifest-transformer code.
