# Module — `src/reinvention_ai_integration_hub/auth` (LLD)

The `src/reinvention_ai_integration_hub/auth` module owns the authentication and authorization boundary for the application, implementing Keycloak-backed JWT validation, OAuth 2.0 token exchange (RFC 8693), and role-based access control through six exported symbols—`TokenClaims`, `get_token_claims`, `validate_token`, `exchange_token`, `resolve_em_token`, and `check_decision`. It depends on a single collaborator, `utils.control_team_event_emitter`, to seed distributed tracing context after token verification. Despite declaring a well-defined public surface suitable for dependency injection into FastAPI route handlers, the module currently exhibits zero fan-in: no other module in the system imports its validators or claim extractors, suggesting either that API routes have not yet been wired or that authentication enforcement remains deferred.

With zero fan-out to domain or infrastructure modules, `auth` operates as a leaf candidate awaiting upstream consumption, though its responsibility statement anticipates integration as a gatekeeper for protected endpoints. The absence of degraded files across `__init__.py`, `dependency.py`, and `keycloak.py` indicates stable token-handling logic, but the lack of real dependents means the module's fitness for production request flows remains unproven in the current graph topology. Architects onboarding should verify that route decorators or middleware layers eventually invoke `get_token_claims` to bind user identity to request scope.

For the complete file manifest and line-level purpose annotations within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/auth`.

_Domain hint: `Authentication & Authorization (Identity/Access Management via Keycloak)`_

## Responsibility

Provides authentication and authorization infrastructure for the application, centered on Keycloak-based JWT token validation and OAuth 2.0 token exchange (RFC 8693). Exposes FastAPI dependency injection utilities (`get_token_claims`) that verify Bearer tokens, extract user claims into `TokenClaims`, enforce role-based access policies via `check_decision`, and seed request context for event tracing. The module is currently isolated in the dependency graph but is designed to be consumed by API route handlers requiring authenticated access.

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
| `src/reinvention_ai_integration_hub/auth/__init__.py` | This file serves as the authentication module's entry point, organizing and exposing authenticati… | — |
| `src/reinvention_ai_integration_hub/auth/dependency.py` | This file provides FastAPI dependency injection for JWT token validation and authorization. It ve… | `TokenClaims`, `get_token_claims` |
| `src/reinvention_ai_integration_hub/auth/keycloak.py` | Provides Keycloak-based authentication and authorization functionality, including JWT token valid… | `_get_jwks`, `_get_signing_key`, `validate_token`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__auth.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
