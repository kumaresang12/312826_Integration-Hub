# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Identity and access management (authentication/authorization) for an AI integration hub`_

## Responsibility

Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-based JWT validation. It exposes a FastAPI dependency (`get_token_claims`) that validates Bearer tokens, extracts verified claims into a `TokenClaims` dataclass, and seeds request-scoped event context, with an optional bypass when Keycloak is disabled. The `keycloak` submodule handles low-level concerns: JWT signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) for acting on behalf of users, and permission checks via role inspection or Keycloak's Decision API. This module is currently isolated in the dependency graph but is designed to be consumed by FastAPI route handlers throughout the hub.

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
- `PyJWT`
- `requests`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's package initializer, aggregating authentication-r… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides a FastAPI dependency for validating Bearer tokens via Keycloak, extracting verified JWT… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak-based authentication and authorization utilities for validating JWTs,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
