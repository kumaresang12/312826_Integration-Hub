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
| `spikes/HUB-006/.dockerignore` | Specifies files and directories to exclude from the Docker build context when building container… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variables for Docker deployment configuration including service port… | — |
| `spikes/HUB-006/.gitignore` | This .gitignore file specifies files and directories that Git should exclude from version control… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker image for the Integration Hub application using Python 3.10 slim base, installs… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub spike (HUB-006), orchestrating the m… | `integration-hub service`, `integration-hub-test service` |
| `spikes/HUB-006/run_tests.py` | This file serves as the main test runner for HUB-006 spike, orchestrating test execution for mult… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | Documentation file containing Mermaid sequence and flowchart diagrams that illustrate the Integra… | — |
| `spikes/HUB-006/shim.drawio` | This file is a UML sequence diagram (draw.io format) that visualizes the architecture and compone… | — |

---

See also: [Modules index](index.md) — every module in this run.
