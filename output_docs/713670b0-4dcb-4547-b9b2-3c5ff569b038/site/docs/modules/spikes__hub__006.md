# Module — `spikes/HUB-006`

_Domain hint: `Enterprise integration hub / connector platform (Salesforce, ServiceNow, Zendesk integrations)`_

## Responsibility

Contains the HUB-006 spike—an exploratory Integration Hub prototype packaged for container-based deployment. It provides Docker/Docker Compose configuration, dependency manifests, environment templates, architectural diagrams (Mermaid sequence diagrams, drawio), and a top-level test runner (`run_tests.py`) that orchestrates connector test suites from the `tests` module (Salesforce, ServiceNow, Zendesk) and emits JSON audit output. The module serves as a self-contained proof-of-concept for validating third-party integration connectors with threat validation and PII filtering workflows.

## Public surface

- `run_tests.py:print_banner`
- `run_tests.py:run_all_tests`
- `run_tests.py:run_specific_connector`
- `docker-compose.yml:integration-hub`
- `docker-compose.yml:test`
- `Dockerfile`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Specifies files and directories to exclude from the Docker build context when building container… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variable configuration for Docker deployment, including application… | — |
| `spikes/HUB-006/.gitignore` | Git ignore file that specifies patterns for files and directories to be excluded from version con… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub application. It uses Python 3.10 as the… | `Docker image` |
| `spikes/HUB-006/README.md` | This is a README file for spike HUB-006, which likely documents an exploratory task or proof-of-c… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines a Docker Compose configuration for the integration-hub service. It specifies the service… | `integration-hub`, `test` |
| `spikes/HUB-006/requirements.txt` | This is a Python requirements file that lists external package dependencies needed for the HUB-00… | — |
| `spikes/HUB-006/run_tests.py` | This file serves as the main test runner for HUB-006, orchestrating test execution across multipl… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | Documents the architecture and data flow for the Integration Hub system using Mermaid diagrams. I… | — |
| `spikes/HUB-006/shim.drawio` | A DrawIO diagram file that visually documents the architecture and interaction flow for the integ… | — |

---

See also: [Modules index](index.md) — every module in this run.
