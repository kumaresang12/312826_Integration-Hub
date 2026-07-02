# Multi-tenant AI agent orchestration and workflow execution (chat completions, MCP tool invocation, agent-to-agent protocol, durable Temporal journeys with human-in-the-loop) Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the bounded contexts and capabilities identified across the Integration Hub codebase. The analysis found 107 distinct contexts and 110 capabilities, ranging from the root monorepo orchestration down to individual API collections and environment configurations.

The dominant context is the multi-tenant chat completions API with workflow execution via Temporal, which surfaces ITSM and document integrations at its core. Supporting contexts span developer tooling (contributor guidelines and coding instructions), DevOps automation (GitHub Actions CI/CD workflows), and API testing infrastructure (Bruno collections for the Execution Service, Postman collections for the Marketplace API). Environment configurations for local development and secrets management round out the testing capabilities.

The tables below break down each context and capability with citations to the underlying source material. Use them to understand how domain concerns are factored across the repository and where specific integration or orchestration logic lives.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 107 | [contexts.md](contexts.md) |
| Business capabilities | 110 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
