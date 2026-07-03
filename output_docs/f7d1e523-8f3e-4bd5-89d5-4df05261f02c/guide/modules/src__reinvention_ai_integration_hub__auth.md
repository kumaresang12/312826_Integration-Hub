# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Identity & Access Management (authentication/authorization via Keycloak/OIDC)`_

## Responsibility

Provides authentication and authorization services for the integration hub, centered on Keycloak/OIDC integration. Handles JWT token validation (RS256 with JWKS caching), OAuth 2.0 Token Exchange (RFC 8693), role-based access control decisions, and exposes a FastAPI dependency (`get_token_claims`) that extracts `TokenClaims` (realm, user info) from bearer tokens and seeds request context for event emission/tracing. The `__init__.py` aggregates the submodules into a unified `auth` namespace for consumers.

## Public surface

- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Collaborators

- `utils.control_team_event_emitter`
- `fastapi`
- `fastapi.security`
- `jwt`
- `requests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's public interface, aggregating and re-exporting au… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT token validation and claims extraction. Integrates… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak authentication and authorization utilities for validating JWT tokens,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
