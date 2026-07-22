# Multi-tenant enterprise AI agent orchestration and workflow execution (LLM chat completions, Temporal-backed journey execution, MCP/A2A tool integration) Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

The Integration Hub repository defines 114 bounded contexts and 117 distinct capabilities that together compose an enterprise AI integration and workflow orchestration platform. At its core, the system delivers multi-tenant chat completions with Temporal-backed execution, surfacing domain concepts that range from CI/CD infrastructure to marketplace integration and secrets management. The vocabulary spans developer tooling—including contributor guidelines and coding instructions—through to runtime concerns like workflow execution testing and API configuration.

Key capabilities anchor around the Execution Service, which orchestrates journey workflows and exposes Bruno API collections for manual testing, and the Marketplace API, tested via Postman collections that exercise GraphQL queries for fetching integrations. Supporting contexts include GitHub Actions workflows for deployment, Bruno environment configs that define local development variables, and foundational project-level instruction files that guide contributors on coding standards. Together these capabilities reflect a multi-layered architecture where integration, orchestration, and extensibility meet operational rigor.

The tables below enumerate every context and capability the analysis detected, offering a reference map of the domain language and functional boundaries in play across the codebase.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 114 | [contexts.md](contexts.md) |
| Business capabilities | 117 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
