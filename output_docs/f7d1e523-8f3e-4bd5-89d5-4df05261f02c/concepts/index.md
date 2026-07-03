# Multi-tenant AI agent orchestration and workflow execution (chat completions, MCP tool invocation, agent-to-agent protocol, durable Temporal journeys with human-in-the-loop) Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page inventories the 107 bounded contexts and 111 capabilities the analysis pipeline identified across the repository. Each context represents a cohesive domain or functional boundary—such as `ai-driven integration/journey orchestration platform` or `devops / ci-cd automation`—while capabilities describe specific responsibilities or artifacts that belong to those contexts.

The substrate surfaces a multi-tenant chat completions API with workflow execution via Temporal, backing ITSM and document integrations, alongside developer tooling contexts like contributor guidelines and CI/CD automation workflows. Testing infrastructure spans both Bruno collections for the `Execution Service` and Postman collections for the `Marketplace API`, reflecting dual paths for validating workflow orchestration and integration endpoints. Environment configuration for local development and secrets management round out the operational contexts.

The tables below break down every detected context and capability, showing how the codebase partitions its concerns. Use this map to understand domain boundaries, locate cross-cutting responsibilities, and spot where integration logic lives relative to core orchestration.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 107 | [contexts.md](contexts.md) |
| Business capabilities | 111 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
