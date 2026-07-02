# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` module serves as the complete spike environment for an enterprise integration hub, orchestrating secure connectivity to third-party SaaS platforms—Salesforce, ServiceNow, and Zendesk—through a Python-based connector gateway backed by policy enforcement (OPA), threat validation, and secret management (Vault). With zero fan-in and a single dependency on the `tests` module, it acts as an isolated composition root for the spike, exporting a public surface that includes both the `integration-hub` and `integration-hub-test` Docker Compose services, the `run_tests.py` orchestration script with its `run_all_tests` and `run_specific_connector` entry points, and containerization artifacts (`Dockerfile`, `docker-compose.yml`). The module's architecture documentation—sequence diagrams in Mermaid and UML from draw.io—traces request flow from the Connector Gateway through the OPA Policy Engine, Threat Validator, Auth Shim, and Response Filter, providing design rationale that the code alone does not convey.

Because this spike has no dependents, it represents a terminal experiment within the broader codebase; changes here will not cascade outward, but the coupling to `tests` means connector integration logic must remain aligned with that module's test harness. The eight files inside—ranging from `.env.example` configuration templates to the top-level test runner—are catalogued in the Codebase Guide entry for `spikes/HUB-006`, which offers a file-by-file breakdown of purpose and responsibilities for readers seeking implementation detail beyond the architectural framing presented here.

_Domain hint: `Enterprise integration / secure connector gateway for third-party SaaS platforms (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 7 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub service`
- `integration-hub-test service`
- `Dockerfile`
- `docker-compose.yml`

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
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub service and test runner. Sets up net… | `integration-hub`, `test-runner` |
| `spikes/HUB-006/run_tests.py` | This file serves as the main test runner for connector integrations (Salesforce, ServiceNow, Zend… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This file documents the complete Integration Hub request flow architecture using Mermaid diagrams… | — |
| `spikes/HUB-006/shim.drawio` | This is a DrawIO diagram file that visualizes the architecture of an integration hub system, show… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
