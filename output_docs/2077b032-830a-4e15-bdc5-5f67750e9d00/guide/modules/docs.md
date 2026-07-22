# Module — `docs`

_Domain hint: `Integration Hub platform documentation (architecture, auth, agent marketplace, reverse engineering QA)`_

## Responsibility

Houses human-readable architectural and operational documentation for the Integration Hub system. It contains a DrawIO diagram of the overall architecture, a comprehensive `architecture.md` describing workflows (request processing, tenant setup, intent classification, plan generation, journey store, agent dispatch, streaming), authentication/authorization details via `decision_api.md` (Decision API, OPA, Keycloak JWKS), marketplace agent OBO token exchange documentation, and a QA handover for the reverse engineering flow. This module is isolated in the dependency graph and serves purely as reference material for developers, architects, and QA rather than being imported by code.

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

See also: [Modules index](index.md) — every module in this run.
