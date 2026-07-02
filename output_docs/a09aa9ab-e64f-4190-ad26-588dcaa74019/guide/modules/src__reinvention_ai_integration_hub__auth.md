# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Authentication & Authorization (Identity/Access Management via Keycloak)`_

## Responsibility

Provides authentication and authorization infrastructure for the application, centered on Keycloak-based JWT token validation and OAuth 2.0 token exchange (RFC 8693). Exposes FastAPI dependency injection utilities (`get_token_claims`) that verify Bearer tokens, extract user claims into `TokenClaims`, enforce role-based access policies via `check_decision`, and seed request context for event tracing. The module is currently isolated in the dependency graph but is designed to be consumed by API route handlers requiring authenticated access.

## Public surface

- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

## Collaborators

- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's entry point, organizing and exposing authenticati… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | This file provides FastAPI dependency injection for JWT token validation and authorization. It ve… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak-based authentication and authorization functionality, including JWT token valid… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
