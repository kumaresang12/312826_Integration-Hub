# Module — `docs` (LLD)

The `docs` module sits outside the runtime dependency graph with zero fan-in and zero fan-out, functioning purely as a reference artifact for engineers, architects, and QA. It consolidates architectural context that explains how Integration Hub orchestrates request processing, tenant setup, intent classification, plan generation, journey store, agent dispatch, and streaming—all material that would otherwise live in scattered wiki pages or slide decks. With five files in its public surface (`IH_architecture.drawio`, `architecture.md`, `decision_api.md`, `marketplace_agent_auth.md`, `reverse_eng_qa_handover.md`), the module documents both high-level workflows and low-level integration points like OPA decision caching, Keycloak JWKS validation, and the marketplace agent OBO token exchange.

Because this module has no collaborators and no dependents, it represents a clean separation between human-readable design artifacts and the executable codebase. The `architecture.md` and `IH_architecture.drawio` files serve as the canonical entry point for understanding system-wide data flows, while `decision_api.md` and `marketplace_agent_auth.md` drill into authentication and authorization boundaries that span multiple runtime modules. The `reverse_eng_qa_handover.md` file provides explicit test scenarios for the Git repository analysis flow, bridging design intent and verification criteria.

For a file-level breakdown of each documentation artifact and its specific coverage area, see the **Codebase Guide** entry for `docs`.

_Domain hint: `Integration Hub platform documentation (architecture, auth, agent marketplace, reverse engineering QA)`_

## Responsibility

Houses human-readable architectural and operational documentation for the Integration Hub system. It contains a DrawIO diagram of the overall architecture, a comprehensive `architecture.md` describing workflows (request processing, tenant setup, intent classification, plan generation, journey store, agent dispatch, streaming), authentication/authorization details via `decision_api.md` (Decision API, OPA, Keycloak JWKS), marketplace agent OBO token exchange documentation, and a QA handover for the reverse engineering flow. This module is isolated in the dependency graph and serves purely as reference material for developers, architects, and QA rather than being imported by code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 5 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `IH_architecture.drawio`
- `architecture.md`
- `decision_api.md`
- `marketplace_agent_auth.md`
- `reverse_eng_qa_handover.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `docs/IH_architecture.drawio` | Contains a DrawIO diagram file that visually documents the Integration Hub architecture, illustra… | — |
| `docs/architecture.md` | Provides comprehensive architectural documentation for Integration Hub, describing system workflo… | — |
| `docs/decision_api.md` | Documentation file describing Integration Hub's authentication and authorization implementation v… | — |
| `docs/marketplace_agent_auth.md` | Documentation file explaining the authentication and authorization flow for Marketplace agents in… | — |
| `docs/reverse_eng_qa_handover.md` | QA handover documentation that describes the Reverse Engineering flow for analyzing Git repositor… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/docs.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
