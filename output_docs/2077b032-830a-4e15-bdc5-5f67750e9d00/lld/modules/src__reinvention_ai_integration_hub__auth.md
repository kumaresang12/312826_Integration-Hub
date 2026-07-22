# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module serves as the system's authentication and authorization boundary, wrapping Keycloak-based JWT validation and policy enforcement. It exposes a seven-symbol public surface—`TokenClaims`, `get_token_claims`, `AuthShimMiddleware`, `validate_token`, `exchange_token`, `resolve_em_token`, and `check_decision`—that together implement Bearer token verification, claims extraction, and request-scoped context seeding for downstream services. The module exhibits zero fan-in and zero fan-out at the inter-module level, meaning no other module directories depend on it and it depends on none; however, it does reach across to four internal collaborators—`repositories.tenant_config_repository`, `services.journey_builder_service`, `utils.control_team_event_emitter`, and `models.chat_completion`—to resolve tenant configuration, decision modes, and event emitters during the authentication pipeline.

This isolation suggests that `auth` functions as a horizontal cross-cutting concern, invoked directly by the FastAPI application layer rather than by peer modules, which keeps coupling low but also means changes to the authentication contract require careful coordination with the web framework integration points. The middleware (`AuthShimMiddleware`) and dependency injection hooks (`get_token_claims`) provide the primary integration seams, validating tokens on ingress and populating the request context with trace IDs and tenant-scoped emitters. Auxiliary capabilities like `exchange_token` and `resolve_em_token` handle downstream service authentication and Enterprise Memory token resolution, ensuring that outbound calls to external systems carry the correct credentials without leaking token exchange logic into business services.

For a file-level inventory of the validation pipeline, middleware implementation, and Keycloak adapter logic, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/auth`, which enumerates `__init__.py`, `dependency.py`, `fastapi_adapter.py`, and `keycloak.py` in detail.

_Domain hint: `Identity, authentication, and authorization (Keycloak-based access control for an AI integration hub)`_

## Responsibility

Provides the authentication and authorization layer for the integration hub, wrapping Keycloak-based JWT validation, token exchange, and policy decision checks. Exposes FastAPI dependencies and middleware (`AuthShimMiddleware`, `get_token_claims`) that enforce Bearer authentication on incoming requests, extract `TokenClaims`, resolve decision modes for chat/intent flows, and seed request-scoped context (trace IDs, event emitters) for downstream services. Also handles auxiliary token concerns such as Enterprise Memory token resolution and downstream service token exchange.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 7 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TokenClaims`
- `get_token_claims`
- `AuthShimMiddleware`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's entry point, aggregating authentication-related c… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | This file implements FastAPI authentication dependencies for JWT Bearer token validation, policy… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/fastapi_adapter.py` | Provides FastAPI middleware and utilities for enforcing Bearer token authentication via Keycloak,… | `AuthShimMiddleware`, `_normalize_path`, `_should_skip` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak authentication and authorization utilities for validating JWT tokens,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
