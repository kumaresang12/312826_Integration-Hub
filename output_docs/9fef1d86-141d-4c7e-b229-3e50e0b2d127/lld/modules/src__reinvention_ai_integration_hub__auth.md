# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module owns the system's identity and access control surface, anchoring on Keycloak and OIDC. It validates RS256 JWTs (with JWKS caching), performs OAuth 2.0 Token Exchange per RFC 8693, and enforces role-based decisions via `check_decision`. The public surface—`get_token_claims`, `validate_token`, `exchange_token`, `resolve_em_token`, `check_decision`, and the `TokenClaims` data class—is consumed by request handlers that need to authenticate callers and seed the `utils.control_team_event_emitter` context with realm and user metadata for tracing.

The module exhibits zero fan-in and zero fan-out within the codebase graph, signaling that while it depends on external libraries (`fastapi.security`, `jwt`, `requests`) and emits events via `utils.control_team_event_emitter`, no other internal module directly imports its symbols. This isolation suggests either that authentication is injected at the composition root (likely a FastAPI app factory) or that consumers rely on FastAPI's dependency injection mechanism (`get_token_claims` as a `Depends` callable) rather than static imports. The lack of dependent modules means changes to the public surface—such as altering `TokenClaims` fields—carry low ripple risk, but also implies the module's integration points are implicit and discoverable only at runtime.

For file-level detail—including `dependency.py` (FastAPI dependency), `keycloak.py` (token validation and exchange), and the aggregating `__init__.py`—consult the Codebase Guide entry for this module.

_Domain hint: `Identity & Access Management (authentication/authorization via Keycloak/OIDC)`_

## Responsibility

Provides authentication and authorization services for the integration hub, centered on Keycloak/OIDC integration. Handles JWT token validation (RS256 with JWKS caching), OAuth 2.0 Token Exchange (RFC 8693), role-based access control decisions, and exposes a FastAPI dependency (`get_token_claims`) that extracts `TokenClaims` (realm, user info) from bearer tokens and seeds request context for event emission/tracing. The `__init__.py` aggregates the submodules into a unified `auth` namespace for consumers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 6 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's public interface, aggregating and re-exporting au… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT token validation and claims extraction. Integrates… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak authentication and authorization utilities for validating JWT tokens,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
