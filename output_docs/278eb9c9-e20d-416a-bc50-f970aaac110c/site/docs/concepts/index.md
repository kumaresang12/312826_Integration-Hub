# Enterprise multi-tenant AI/agent orchestration platform — LLM chat completion, agent registry (A2A/MCP), and durable multi-phase 'journey' workflow execution with Human-in-the-Loop Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page maps the conceptual architecture of the Integration Hub codebase, revealing 108 distinct bounded contexts and 110 capabilities identified across the repository. The platform is built around a multi-tenant AI chat and integration core that combines journey builder APIs, MCP tool integration, and Temporal workflow orchestration to enable agent-based multi-phase workflows with human-in-the-loop controls.

The substrate shows strong separation of concerns: developer tooling contexts like `.github/copilot-instructions.md` configure AI assistant behavior, while DevOps contexts automate CI/CD pipelines that build and deploy Docker images. The execution service capabilities surface repeatedly, indicating this is a primary integration point where workflow orchestration APIs are tested via Bruno collections. Marketplace API contexts appear alongside secret management capabilities, suggesting a platform designed to compose and distribute integrations across tenants.

The tables below break down each context and capability with file references and descriptions. Use them to understand where specific domain concepts live in the codebase and how capabilities map to implementation artifacts.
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
