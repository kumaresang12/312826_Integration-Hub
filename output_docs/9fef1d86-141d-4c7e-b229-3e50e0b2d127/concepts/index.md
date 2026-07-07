# Multi-tenant agentic AI orchestration / integration hub — LLM chat completions, journey (workflow) planning and durable execution, MCP tool and A2A agent invocation, with ITSM and marketplace agent integrations Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the bounded contexts, capabilities, and domain language that structure the reinvention-ai-integration-hub repository. The codebase implements a multi-tenant chat completions API with workflow execution via Temporal, backing ITSM and document integrations under the Journey Builder product name. The analysis identified 114 distinct contexts and 118 capabilities across the system's subsystems, tooling, and deployment infrastructure.

The most prominent capabilities span the CI/CD workflows that deploy the Integration Hub, the Execution Service that orchestrates journeys through Bruno API tests, and the Marketplace API tested via Postman collections for GraphQL queries and secrets management. Developer tooling surfaces through coding instruction files that standardize contributor practices, while environment configurations distinguish local development from production deployments. These contexts reveal a system designed for extensibility, with clear boundaries between workflow orchestration, external marketplace integrations, and the core chat completions layer.

The tables below enumerate every detected context and capability, linking each to its source location and providing the analysis pipeline's extracted descriptions. Use this index to navigate the repository's conceptual architecture and locate where specific concerns are implemented.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 114 | [contexts.md](contexts.md) |
| Business capabilities | 118 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
