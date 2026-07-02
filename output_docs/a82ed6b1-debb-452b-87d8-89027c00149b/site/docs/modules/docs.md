# Module — `docs`

_Domain hint: `Developer/QA documentation for the Integration Hub platform`_

## Responsibility

Houses human-readable and diagrammatic documentation for the Integration Hub system, covering overall architecture (tech stack, data flow, sequence diagrams), the Marketplace agent authentication/authorization flow (OAuth OBO with Keycloak and secret retrieval from the Marketplace GraphQL API), QA handover notes for the Reverse Engineering flow feature, and a DrawIO diagram visualizing frontend, orchestration, and processing components. This module is isolated in the dependency graph — it contains no code and is not imported by other modules; it exists purely as reference material for developers and QA.

## Public surface

- `architecture.md`
- `marketplace_agent_auth.md`
- `reverse_eng_qa_handover.md`
- `IH_architecture.drawio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `docs/IH_architecture.drawio` | This is a diagram file (DrawIO format) that visually documents the Integration Hub architecture.… | — |
| `docs/architecture.md` | This file documents the Integration Hub system's architecture, including its tech stack (Node.js,… | — |
| `docs/marketplace_agent_auth.md` | This documentation file describes the authentication and authorization flow for Marketplace agent… | `AgentRegistryCreate`, `marketplace_info`, `agent_card`, … (+2) |
| `docs/reverse_eng_qa_handover.md` | Documentation file that provides QA testing guidance for the Reverse Engineering flow feature, wh… | — |

---

See also: [Modules index](index.md) — every module in this run.
