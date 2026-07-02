# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` directory serves as the composition root for the Reinvention AI Integration Hub, exposing a FastAPI application instance and lifecycle hooks (`startup_event`, `shutdown_event`) that wire together five distinct API router namespaces: chat, evaluation, health, models, and agents. Its public surface also includes two exception handlers (`http_exception_handler`, `unhandled_exception_handler`) that normalize error responses across the entire HTTP boundary. The module collaborates with eleven runtime-imported components—ranging from `routers.chat` to `tenantconfig.database`—but the dependency graph records zero fan-in and zero fan-out, meaning no other tracked module explicitly imports symbols from this package; instead, it acts as a top-level entry point invoked directly by an application server, typical of a microservice main.

Because this module sits at the composition root, changes to its startup sequence, CORS policy, or exception-handling middleware ripple through every route in the system. The isolation (zero dependents) signals that consumers interact via HTTP rather than Python imports, which limits coupling but makes runtime configuration errors harder to catch statically. The module also manages database migrations via Alembic during the startup event, embedding schema evolution into the application lifecycle rather than externalizing it to CI/CD pipelines.

For the two constituent files—`__init__.py` and `app.py`—consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub`, which enumerates their purposes and cross-references the routers and services they orchestrate.

_Domain hint: `AI/LLM integration hub — a service aggregating chat, agent, model, and evaluation APIs for an enterprise 'reinvention' platform`_

## Responsibility

Serves as the top-level package for the Reinvention AI Integration Hub, exposing a FastAPI application (`app.py`) that acts as the primary HTTP entry point. It wires together API routers (chat, evaluation, health, models, agents), manages application startup/shutdown lifecycle including database migrations via Alembic, configures CORS and static file serving, and installs custom exception handlers for uniform error reporting. The graph indicates this module is currently isolated (no tracked intra-project fan-in/fan-out), so it appears to be a standalone service boundary that integrates with sibling components (routers, services, execution service, tenant config) via runtime imports rather than tracked package dependencies.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 5 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `startup_event`
- `shutdown_event`
- `http_exception_handler`
- `unhandled_exception_handler`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | This is an empty package initialization file that marks the reinvention_ai_integration_hub direct… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
