# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module delivers Keycloak-backed authentication and authorization for the integration hub, exposing a public surface of six symbols: `TokenClaims`, `get_token_claims`, `validate_token`, `exchange_token`, `resolve_em_token`, and `check_decision`. Its core responsibility spans JWT Bearer token validation against JWKS-fetched signing keys, OAuth 2.0 token exchange per RFC 8693, and role/permission-based access control decisions. The module composes three files—`__init__.py`, `dependency.py`, and `keycloak.py`—and pulls in `fastapi`, `fastapi.security`, `jwt`, and `requests` alongside the hub's own `utils.control_team_event_emitter` to seed request-scoped event context after claims extraction.

Both fan-in and fan-out register as zero, signaling that no other hub module currently imports this auth package and it imports no sibling modules, despite its natural role as a cross-cutting security layer. This isolation suggests either the module is newly introduced or the dependency graph has yet to reflect typical consumption by handlers or middleware. The `get_token_claims` function is designed as a FastAPI dependency, making it straightforward for route handlers to inject validated `TokenClaims` dataclasses once wiring is in place.

For the three files that implement token validation, exchange flows, and dependency injection logic, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/auth`, which enumerates each file's purpose and interdependencies within the module.

_Domain hint: `Authentication & Authorization (Keycloak/OAuth2/JWT)`_

## Responsibility

Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keycloak integration. It handles JWT Bearer token validation using JWKS-fetched signing keys, OAuth 2.0 token exchange (RFC 8693), and role/permission-based access decisions. Exposes FastAPI dependency injection (`get_token_claims`) that verifies incoming tokens, extracts user and realm claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for downstream emitters.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the auth module's package initializer, consolidating authentication-related f… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT Bearer token validation and authorization. It verif… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak-based authentication and authorization utilities, including JWT token validatio… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
