# Module — `spikes/HUB-006`

_Domain hint: `Integration Hub / connector platform for third-party SaaS systems (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the top-level scaffolding and deployment configuration for the HUB-006 Integration Hub spike, including Docker containerization (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`), version control hygiene (`.gitignore`), architectural documentation (`sequencediagram.md`, `shim.drawio`), and a consolidated test runner (`run_tests.py`) that orchestrates connector test suites for Salesforce, ServiceNow, and Zendesk by composing test cases from the `tests` module and exporting audit events.

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Specifies patterns for files and directories that should be excluded from the Docker build contex… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variable configuration template for Docker deployment of the Integra… | — |
| `spikes/HUB-006/.gitignore` | Specifies files and directories to be ignored by Git version control for the HUB-006 project, inc… | — |
| `spikes/HUB-006/Dockerfile` | Defines the Docker image configuration for the Integration Hub application. Sets up Python 3.10 r… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines a Docker Compose configuration for the Integration Hub spike (HUB-006), orchestrating ser… | — |
| `spikes/HUB-006/run_tests.py` | This file serves as a test runner that executes test suites for multiple connectors (Salesforce,… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This file documents the Integration Hub system's request flow architecture through sequence and f… | — |
| `spikes/HUB-006/shim.drawio` | This is a draw.io diagram file (XML format) that visualizes the architecture, component relations… | — |

---

See also: [Modules index](index.md) — every module in this run.
