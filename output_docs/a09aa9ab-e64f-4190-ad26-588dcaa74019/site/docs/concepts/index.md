# Multi-tenant AI/LLM agent orchestration and enterprise workflow (‘journey’) execution Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the 109 bounded contexts and 110 capabilities identified across the repository. The system centers on an AI Integration Hub and Journey Builder platform that orchestrates chat completions and workflow execution over Temporal, exposing both execution and marketplace APIs for testing and integration.

The repository distinguishes contexts spanning `ai integration hub / journey builder platform`, `ci/cd pipeline configuration for a python-based integration hub deployed to kubernetes`, and `workflow/journey execution and orchestration api testing`. Key capabilities include the repository root configuration, developer tooling for AI assistant instructions, and the GitHub Actions CI/CD entrypoint that triggers on pull requests. Bruno API testing collections define request configurations for the Execution Service and Marketplace API, with the latter handling secrets management integration in local environments.

The tables below break down each context and capability with supporting evidence from the codebase. Use them to understand how domain boundaries are drawn and which system responsibilities cluster together.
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
