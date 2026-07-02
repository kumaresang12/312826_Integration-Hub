# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the bounded contexts and capabilities discovered across the repository. The analysis identified 109 distinct contexts and 110 capabilities, representing the conceptual domains and functional units that structure the codebase. These elements form the semantic map developers navigate when working with the system.

The repository centers on an AI Integration Hub built as a workflow orchestration platform. Core capabilities include the root `Journey Builder API` module, which provides chat completion endpoints and automation primitives, and the `Execution Service`, which handles journey execution through a tested HTTP API surface. Supporting contexts span developer tooling (AI assistant configuration via `instructions`), CI/CD automation (`workflows` defining GitHub Actions pipelines), and marketplace integration (GraphQL-based secrets retrieval through the `Marketplace API`). Environment configuration capabilities like `environments` enable local development workflows for these services.

The tables below enumerate all contexts and capabilities with their descriptions and source locations. Use this glossary to understand how the system partitions responsibilities and where to find implementation details for each domain concern.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 109 | [contexts.md](contexts.md) |
| Business capabilities | 110 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
