# Module — `docs`

_Domain hint: `Integration Hub / developer documentation`_

## Responsibility

Houses project documentation assets describing the Integration Hub's architecture and workflows. Contents include an architectural draw.io diagram, a comprehensive architecture markdown covering the API Gateway, orchestration service, integrations, and tools, an authentication-flow document for Marketplace agents (registration and OBO token exchange), and a QA handover guide for the Reverse Engineering flow. This module is isolated in the dependency graph — it neither imports from nor is imported by other code modules, serving purely as human-readable reference material.

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `docs/IH_architecture.drawio` | Contains architectural diagrams in Diagrams.net (draw.io) XML format that visualize the Integrati… | — |
| `docs/architecture.md` | Provides comprehensive architecture documentation for the Integration Hub system, describing its… | — |
| `docs/marketplace_agent_auth.md` | This documentation file describes the authentication flow for Marketplace agents, detailing the r… | — |
| `docs/reverse_eng_qa_handover.md` | Documentation file providing QA testing guidelines for the Reverse Engineering flow. Describes ho… | — |

---

See also: [Modules index](index.md) — every module in this run.
