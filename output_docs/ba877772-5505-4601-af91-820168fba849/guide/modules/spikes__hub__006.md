# Module — `spikes/HUB-006`

_Domain hint: `Enterprise SaaS integration / API gateway with security policy enforcement (integration hub for connectors like Salesforce, ServiceNow, Zendesk)`_

## Responsibility

This module is a spike/prototype (HUB-006) for an Integration Hub system that mediates requests between clients and external SaaS connectors (Salesforce, ServiceNow, Zendesk). It provides the deployment scaffolding (Dockerfile, docker-compose.yml, requirements.txt, .env.example) and a test orchestration entry point (`run_tests.py`) that executes connector integration tests via the `tests` module and exports audit events. Architectural documentation (sequencediagram.md, shim.drawio) describes the request flow through policy checks (OPA), threat validation, token exchange (Auth Shim/Vault), connector invocation, and PII response filtering.

## Public surface

- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub (docker service)`
- `test-runner (docker service)`

## Collaborators

- `tests`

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

See also: [Modules index](index.md) — every module in this run.
