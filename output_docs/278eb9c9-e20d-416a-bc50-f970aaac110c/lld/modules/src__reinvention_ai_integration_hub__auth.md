# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module furnishes a Keycloak-integrated authentication and authorization layer for the AI integration hub, handling JWT Bearer token validation via JWKS signature verification, OAuth 2.0 token exchange per RFC 8693, and role-based permission checks. Its public surface—`validate_token`, `exchange_token`, `resolve_em_token`, `check_decision`, and the FastAPI dependency `get_token_claims` (which surfaces a `TokenClaims` dataclass)—provides route handlers with a verified identity context while seeding request-scoped tracing metadata via `utils.control_team_event_emitter`. The module depends on `fastapi`, `fastapi.security`, `jwt`, and `requests` for token introspection and HTTP calls to the Keycloak server, but the substrate reveals zero fan-in and zero fan-out to other internal modules, signaling that no sibling module currently imports its exports and it imports no peer code in return.

This isolation raises a design question: the module is architected as a reusable auth layer yet remains uncoupled from the rest of the codebase, suggesting either that route definitions live elsewhere and will dynamically inject `get_token_claims`, or that integration is still pending. The absence of dependent modules means readers will not find call-sites by tracing the dependency graph; instead, look for FastAPI `Depends()` annotations in handler files outside this subtree. The module contains three files—`__init__.py`, `dependency.py`, and `keycloak.py`—with no degraded artifacts, indicating stable internal structure.

For a file-by-file breakdown of `dependency.py` (which houses `get_token_claims`) and `keycloak.py` (which implements the token validation and permission logic), consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/auth`.

_Domain hint: `Identity and Access Management (Keycloak-based authentication/authorization for an AI integration hub)`_

## Responsibility

Provides authentication and authorization primitives for the reinvention_ai_integration_hub system, integrating with Keycloak for identity management. Handles JWT Bearer token validation via JWKS signature verification, OAuth 2.0 token exchange (RFC 8693), role-based access control, and permission decision checks. Exposes a FastAPI dependency (`get_token_claims`) that extracts verified claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for tracing/auditing. This module appears isolated in the dependency graph but is intended as a reusable auth layer for API route handlers.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication package entry point, aggregating authentication-related mo… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI authentication dependency that validates JWT Bearer tokens, extracts verified cl… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak authentication and authorization utilities including JWT token validation, toke… | `validate_token`, `exchange_token`, `resolve_em_token`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
