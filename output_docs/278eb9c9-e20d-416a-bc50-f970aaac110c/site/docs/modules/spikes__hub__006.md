# Module — `spikes/HUB-006`

_Domain hint: `Enterprise integration / secure connector hub (Salesforce, ServiceNow, Zendesk) with threat and PII policy enforcement`_

## Responsibility

This module (spike HUB-006) is an experimental Integration Hub prototype that provides containerized infrastructure and a test harness for validating multiple external connector integrations (Salesforce, ServiceNow, Zendesk). It packages the application via `Dockerfile` and `docker-compose.yml` (defining `integration-hub` and `integration-hub-test` services), documents the request-flow architecture (threat validation, PII filtering, policy evaluation) via `sequencediagram.md` and `shim.drawio`, and orchestrates connector test execution through `run_tests.py`, which composes suites from the `tests` module and exports audit events to JSON.

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub`
- `integration-hub-test`

## Collaborators

- `tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | Defines patterns for files and directories that should be excluded from the Docker build context… | — |
| `spikes/HUB-006/.env.example` | Provides an example environment variable configuration file template for Docker deployment of the… | — |
| `spikes/HUB-006/.gitignore` | Specifies files and directories to exclude from Git version control for the Integration Hub proje… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub application. It sets up a Python 3.10-sl… | — |
| `spikes/HUB-006/README.md` | This is a README file for spike HUB-006, likely documenting an experimental or investigative task… | — |
| `spikes/HUB-006/docker-compose.yml` | Defines Docker Compose configuration for the integration-hub application, orchestrating a main se… | `integration-hub`, `integration-hub-test` |
| `spikes/HUB-006/requirements.txt` | Specifies Python package dependencies and their versions for the HUB-006 spike project. This requ… | — |
| `spikes/HUB-006/run_tests.py` | This file serves as a test runner for multiple connector test suites (Salesforce, ServiceNow, Zen… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This is a documentation file that describes the Integration Hub system's request flow architectur… | — |
| `spikes/HUB-006/shim.drawio` | This file is a diagram (draw.io format) documenting the architectural interaction flow for a secu… | — |

---

See also: [Modules index](index.md) — every module in this run.
