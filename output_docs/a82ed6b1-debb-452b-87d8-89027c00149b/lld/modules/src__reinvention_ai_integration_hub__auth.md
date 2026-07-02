# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module implements Keycloak-based JWT authentication and authorization, exposing a six-symbol public surface anchored by the `get_token_claims` FastAPI dependency and the `TokenClaims` dataclass. It handles signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) via `exchange_token`, and permission checks through `check_decision`, while also seeding request-scoped telemetry by collaborating with `utils.control_team_event_emitter`. The module supports a bypass mode when Keycloak is disabled, making it suitable for both production identity flows and local development scenarios.

Despite offering a complete authentication stack, this module currently exhibits zero fan-in and zero fan-out within the codebase—no other internal modules depend on it, and it depends on no sibling modules. This isolation suggests either that route handlers have not yet wired in `get_token_claims` as a FastAPI dependency, or that authentication logic remains decoupled by design until integration routes are implemented. The five external collaborators (`fastapi`, `fastapi.security`, `PyJWT`, `requests`, and the event emitter) confirm that the module is production-ready but awaiting consumers.

For the three files that implement token validation in `dependency.py`, low-level Keycloak operations in `keycloak.py`, and package exports in `__init__.py`, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/auth`.

_Domain hint: `Identity and access management (authentication/authorization) for an AI integration hub`_

## Responsibility

Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-based JWT validation. It exposes a FastAPI dependency (`get_token_claims`) that validates Bearer tokens, extracts verified claims into a `TokenClaims` dataclass, and seeds request-scoped event context, with an optional bypass when Keycloak is disabled. The `keycloak` submodule handles low-level concerns: JWT signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) for acting on behalf of users, and permission checks via role inspection or Keycloak's Decision API. This module is currently isolated in the dependency graph but is designed to be consumed by FastAPI route handlers throughout the hub.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's package initializer, aggregating authentication-r… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides a FastAPI dependency for validating Bearer tokens via Keycloak, extracting verified JWT… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | This file provides Keycloak-based authentication and authorization utilities for validating JWTs,… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
