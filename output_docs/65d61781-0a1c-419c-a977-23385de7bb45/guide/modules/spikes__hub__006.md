# Module — `spikes/HUB-006`

_Domain hint: `Enterprise integration / secure connector gateway for third-party SaaS platforms (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub service`
- `integration-hub-test service`
- `Dockerfile`
- `docker-compose.yml`

## Collaborators

- `tests`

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

See also: [Modules index](index.md) — every module in this run.
