# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Identity, authentication, and authorization (Keycloak-based access control for an AI integration hub)`_

## Responsibility

Provides the authentication and authorization layer for the integration hub, wrapping Keycloak-based JWT validation, token exchange, and policy decision checks. Exposes FastAPI dependencies and middleware (`AuthShimMiddleware`, `get_token_claims`) that enforce Bearer authentication on incoming requests, extract `TokenClaims`, resolve decision modes for chat/intent flows, and seed request-scoped context (trace IDs, event emitters) for downstream services. Also handles auxiliary token concerns such as Enterprise Memory token resolution and downstream service token exchange.

## Public surface

- `TokenClaims`
- `get_token_claims`
- `AuthShimMiddleware`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Collaborators

- `repositories.tenant_config_repository`
- `services.journey_builder_service`
- `utils.control_team_event_emitter`
- `models.chat_completion`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's entry point, aggregating authentication-related c… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | This file implements FastAPI authentication dependencies for JWT Bearer token validation, policy… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/fastapi_adapter.py` | Provides FastAPI middleware and utilities for enforcing Bearer token authentication via Keycloak,… | `AuthShimMiddleware`, `_normalize_path`, `_should_skip` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak authentication and authorization utilities for validating JWT tokens,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
