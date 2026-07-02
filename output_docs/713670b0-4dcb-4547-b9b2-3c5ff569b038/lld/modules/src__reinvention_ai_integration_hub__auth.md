# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module furnishes Keycloak-based JWT validation and token exchange for the integration hub, exposing a six-symbol public surface anchored by the `get_token_claims` FastAPI dependency and the `TokenClaims` data class. Its responsibility spans signature verification against JWKS, role-based authorization decisions via `check_decision`, and RFC 8693 token exchange through `exchange_token` and `resolve_em_token`. Notably, the substrate reveals zero fan-in and zero fan-out: no other modules import from `auth`, and `auth` itself depends on no sibling modules—only the external collaborator `utils.control_team_event_emitter` for telemetry context seeding. This isolation suggests either that route handlers have not yet adopted `get_token_claims` as a dependency, or that the call-graph analysis has not yet captured FastAPI's declarative dependency injection.

The public surface is designed for consumption by API layers: `get_token_claims` extracts Bearer tokens from headers, validates them, and yields `TokenClaims` instances that downstream handlers can request via function parameters. The module includes a bypass mode when Keycloak is disabled, meaning authorization logic degrades gracefully in development or test environments. Because no dependent modules appear in the substrate, reviewers should verify whether route definitions in other modules actually reference `get_token_claims`—if they do, the missing fan-in may indicate a limitation in static analysis of FastAPI's `Depends()` pattern rather than a true orphan.

For the three constituent files and their line-level purposes, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/auth`.

_Domain hint: `Identity and access management (authentication/authorization) for an AI integration hub`_

## Responsibility

Provides authentication and authorization infrastructure for the Reinvention AI Integration Hub, centered on Keycloak-based JWT validation. Exposes a FastAPI dependency (`get_token_claims`) that extracts Bearer tokens, validates signatures against JWKS, and produces `TokenClaims` while seeding downstream telemetry context. Also offers OAuth 2.0 token exchange (RFC 8693), role-based access decisions, and a bypass mode when Keycloak is disabled. This module appears isolated in the current dependency graph but is designed to be consumed as a FastAPI security dependency by API route modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 6 symbol(s) |
| Collaborators | 1 |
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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication package entry point for the Reinvention AI Integration Hub… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | Provides FastAPI dependency injection for JWT authentication via Keycloak, extracting and validat… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak authentication and authorization utilities including JWT validation, JWKS-based… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
