# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` module is a prototype integration hub that orchestrates SaaS connector traffic—Salesforce, ServiceNow, Zendesk—through a layered security pipeline including OPA policy checks, Vault token exchange, and PII filtering. Its public surface exposes two Docker services (`integration-hub` and `test-runner`) plus three Python entry points (`run_all_tests`, `run_specific_connector`, `print_banner`) that wrap test orchestration logic delegated to the `tests` collaborator. With fan-out of 1 and fan-in of 0, this module sits at the edge of the dependency graph as a leaf composition root, consuming test capabilities but exporting no reusable abstractions to other modules.

The deployment scaffolding dominates the artifact set: `Dockerfile`, `docker-compose.yml`, `requirements.txt`, and `.env.example` configure containerized execution, while `sequencediagram.md` and `shim.drawio` document request flows through the Auth Shim and threat validation layers. The spike depends solely on `tests` to drive connector integration validation and audit event export, meaning the core hub logic itself is not decomposed into collaborating modules—everything resides within this single directory. This is typical for exploratory code where architectural boundaries have not yet solidified.

For the file-level inventory of `spikes/HUB-006`—including the test orchestrator `run_tests.py` and deployment manifests—consult the Codebase Guide entry for this module, which enumerates all 10 artifacts and their individual purposes.

_Domain hint: `Enterprise SaaS integration / API gateway with security policy enforcement (integration hub for connectors like Salesforce, ServiceNow, Zendesk)`_

## Responsibility

This module is a spike/prototype (HUB-006) for an Integration Hub system that mediates requests between clients and external SaaS connectors (Salesforce, ServiceNow, Zendesk). It provides the deployment scaffolding (Dockerfile, docker-compose.yml, requirements.txt, .env.example) and a test orchestration entry point (`run_tests.py`) that executes connector integration tests via the `tests` module and exports audit events. Architectural documentation (sequencediagram.md, shim.drawio) describes the request flow through policy checks (OPA), threat validation, token exchange (Auth Shim/Vault), connector invocation, and PII response filtering.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 5 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub (docker service)`
- `test-runner (docker service)`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`tests`](./tests.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Specifies files and directories to exclude from the Docker build context when building Docker ima… | — |
| `spikes/HUB-006/.env.example` | Provides an example environment configuration template for Docker deployment settings. Contains p… | — |
| `spikes/HUB-006/.gitignore` | Configures Git to ignore common Python development artifacts, virtual environments, IDE configura… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub application. It sets up a Python 3.11 en… | — |
| `spikes/HUB-006/README.md` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub service and test runner. Sets up net… | `integration-hub`, `test-runner` |
| `spikes/HUB-006/requirements.txt` | Specifies Python package dependencies for the HUB-006 spike/prototype. Lists required libraries a… | — |
| `spikes/HUB-006/run_tests.py` | This file serves as the main test runner for connector integrations (Salesforce, ServiceNow, Zend… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This file documents the complete Integration Hub request flow architecture using Mermaid diagrams… | — |
| `spikes/HUB-006/shim.drawio` | This is a DrawIO diagram file that visualizes the architecture of an integration hub system, show… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
