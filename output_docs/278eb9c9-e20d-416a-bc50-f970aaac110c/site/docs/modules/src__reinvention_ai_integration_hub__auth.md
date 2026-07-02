# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Identity and Access Management (Keycloak-based authentication/authorization for an AI integration hub)`_

## Responsibility

Provides authentication and authorization primitives for the reinvention_ai_integration_hub system, integrating with Keycloak for identity management. Handles JWT Bearer token validation via JWKS signature verification, OAuth 2.0 token exchange (RFC 8693), role-based access control, and permission decision checks. Exposes a FastAPI dependency (`get_token_claims`) that extracts verified claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for tracing/auditing. This module appears isolated in the dependency graph but is intended as a reusable auth layer for API route handlers.

## Public surface

- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Collaborators

- `fastapi`
- `fastapi.security`
- `jwt`
- `requests`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication package entry point, aggregating authentication-related mo… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI authentication dependency that validates JWT Bearer tokens, extracts verified cl… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak authentication and authorization utilities including JWT token validation, toke… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
