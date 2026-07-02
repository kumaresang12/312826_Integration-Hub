# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Authentication & Authorization (Keycloak/OAuth2/JWT)`_

## Responsibility

Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keycloak integration. It handles JWT Bearer token validation using JWKS-fetched signing keys, OAuth 2.0 token exchange (RFC 8693), and role/permission-based access decisions. Exposes FastAPI dependency injection (`get_token_claims`) that verifies incoming tokens, extracts user and realm claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for downstream emitters.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the auth module's package initializer, consolidating authentication-related f… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT Bearer token validation and authorization. It verif… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak-based authentication and authorization utilities, including JWT token validatio… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
