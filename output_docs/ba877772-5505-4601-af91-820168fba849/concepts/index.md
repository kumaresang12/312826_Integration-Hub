# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Concepts

<!-- alpha8-narrative:overview -->
## Overview

This page captures the bounded contexts and capabilities identified across the Integration Hub codebase. Each entry maps a technical module or subsystem to its business domain, surfacing how distinct concerns — from multi-tenant conversational AI orchestration to CI/CD automation — are organized and separated within the repository.

The primary capability centers on a multi-tenant conversational AI backend that powers workflow orchestration through Journey Builder and ITSM integration. Supporting capabilities span contributor governance, GitHub Actions CI/CD workflows for Python deployments to Kubernetes/EKS, and API testing tooling for the Execution Service and Marketplace endpoints. Together these contexts reflect a system built to compose and execute multi-step journeys while managing OAuth secrets, environment configuration, and developer onboarding through structured Markdown instructions.

Use the table below to explore each capability in detail, understand which parts of the codebase belong to which domain, and identify where cross-cutting concerns like testing infrastructure and deployment automation intersect with core business logic.
<!-- /alpha8-narrative:overview -->
Domain-level view of the system: bounded contexts, business capabilities, the actors who use them, and a narrative data model. Companion to the technical Reference surface — same source data, different framing for a non-technical reader.

| Area | Count | Page |
|---|---|---|
| Bounded contexts | 110 | [contexts.md](contexts.md) |
| Business capabilities | 110 | [capability-matrix.md](capability-matrix.md) |
| Actors | 0 | [actors.md](actors.md) |
| Domain entities | 139 | [data-model.md](data-model.md), [terms.md](terms.md) |

Pages:

- [Bounded contexts](contexts.md) — independent areas of the domain, each with its own language and rules.
- [Actors](actors.md) — who interacts with the system, and which capabilities they use.
- [Capability matrix](capability-matrix.md) — capability × bounded-context × code (modules + routes) join.
- [Glossary](terms.md) — alphabetical reference for every entity and capability name.
- [Data model](data-model.md) — narrative ER with the top-20 most central entities.
