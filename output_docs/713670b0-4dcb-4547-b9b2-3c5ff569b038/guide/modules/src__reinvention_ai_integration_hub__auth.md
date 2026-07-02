# Module — `src/reinvention_ai_integration_hub/auth`

_Domain hint: `Identity and access management (authentication/authorization) for an AI integration hub`_

## Responsibility

Provides authentication and authorization infrastructure for the Reinvention AI Integration Hub, centered on Keycloak-based JWT validation. Exposes a FastAPI dependency (`get_token_claims`) that extracts Bearer tokens, validates signatures against JWKS, and produces `TokenClaims` while seeding downstream telemetry context. Also offers OAuth 2.0 token exchange (RFC 8693), role-based access decisions, and a bypass mode when Keycloak is disabled. This module appears isolated in the current dependency graph but is designed to be consumed as a FastAPI security dependency by API route modules.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication package entry point for the Reinvention AI Integration Hub… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT authentication via Keycloak, extracting and validat… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak authentication and authorization utilities including JWT validation, JWKS-based… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
