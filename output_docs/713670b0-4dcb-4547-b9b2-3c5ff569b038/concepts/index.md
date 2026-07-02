# Multi-tenant AI/LLM agent orchestration and workflow (journey) execution platform for enterprise automation (ITSM, integration hub) Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

The Integration Hub encompasses 108 bounded contexts and 110 capabilities, forming the conceptual architecture of a journey orchestration platform built on Temporal workflows. At the center sits the `ai integration hub / journey builder` context, which defines the platform's core mission: orchestrating chat completions and temporal-based workflow execution within an ITSM and enterprise automation domain.

The substrate reveals a strong separation between runtime concerns and contributor experience. The `developer tooling / contributor guidelines` capability houses project-level coding standards and AI assistant instructions, while dedicated contexts manage CI/CD automation and API testing environments for the Execution Service. The presence of both Bruno and Postman collections—such as the `Marketplace API` GraphQL integration—signals that API contracts and secrets management are first-class concerns across the platform's many integrations.

The tables below enumerate every context and capability detected in the repository, providing a complete map of the system's conceptual boundaries and the responsibilities they encapsulate.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 108 | [contexts.md](contexts.md) |
| Business capabilities | 110 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
