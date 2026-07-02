# Module — `spikes/HUB-006` (LLD)

The `spikes/HUB-006` directory houses a self-contained prototype for an Integration Hub service that orchestrates policy enforcement, threat validation, token exchange, and PII filtering across external SaaS connectors (Salesforce, ServiceNow, Zendesk). Its public surface exposes a `Dockerfile` and `docker-compose.yml` for containerized deployment, `run_tests.py` functions (`print_banner`, `run_all_tests`, `run_specific_connector`) for test orchestration, and the `hub.integration_hub` entrypoint that boots the service. With zero fan-in and single-module fan-out to `tests`, this spike operates as a leaf in the dependency graph—consuming integration tests from `tests` but offering no exports to the rest of the codebase, reinforcing its status as an exploratory sandbox rather than a reusable library.

The module's ten files include architectural artifacts (`README.md`, `sequencediagram.md`, `shim.drawio`) alongside deployment scaffolding (`.dockerignore`, `.env.example`, `requirements.txt`), signaling that the spike prioritizes demonstrating the integration flow end-to-end over packaging discrete capabilities. Because `run_tests.py` drives connector tests and emits audit events, reviewers seeking runtime behaviour will find the test harness a more informative starting point than the entrypoint itself. The composition aligns with spike discipline: enough infrastructure to validate the policy→vault→connector→filter pipeline in a realistic container environment, but no broader API contract that would invite coupling from production modules.

Consult the **Codebase Guide** entry for `spikes/HUB-006` to see the complete file listing and explore the sequencing documentation that details OPA policy checks and vault token flow.

_Domain hint: `Enterprise integration / API gateway with security policy enforcement (OPA), secrets management, and PII protection for SaaS connector integrations (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Spike HUB-006 is a self-contained prototype/spike directory for an Integration Hub service that routes requests through policy checks, threat validation, token exchange (via an auth shim/vault), and PII response filtering before invoking external connectors (Salesforce, ServiceNow, Zendesk). It provides the containerization scaffolding (Dockerfile, docker-compose.yml, .dockerignore, .env.example, requirements.txt), architectural documentation (README.md, sequencediagram.md, shim.drawio), and a top-level test runner (run_tests.py) that drives connector integration tests from the `tests` module and emits audit events.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `Dockerfile (Integration Hub image)`
- `docker-compose.yml services: integration-hub, test`
- `run_tests.py: print_banner, run_all_tests, run_specific_connector`
- `hub.integration_hub (container entrypoint)`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`tests`](./tests.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded from… | — |
| `spikes/HUB-006/.env.example` | Provides example environment variable configuration for Docker deployment, specifying service por… | — |
| `spikes/HUB-006/.gitignore` | This .gitignore file defines patterns for Git to exclude Python build artifacts, virtual environm… | — |
| `spikes/HUB-006/Dockerfile` | Defines a Docker container image for the Integration Hub service using Python 3.10-slim base. Set… | `Docker image for Integration Hub` |
| `spikes/HUB-006/README.md` | This README file documents spike HUB-006, providing context, implementation details, and findings… | — |
| `spikes/HUB-006/docker-compose.yml` | Docker Compose configuration file that defines services for an integration hub application, inclu… | `integration-hub`, `test` |
| `spikes/HUB-006/requirements.txt` | This is a Python requirements file that lists external dependencies needed for the project. It sp… | — |
| `spikes/HUB-006/run_tests.py` | This file is a test runner that orchestrates and executes integration tests for multiple connecto… | `print_banner`, `run_all_tests`, `run_specific_connector` |
| `spikes/HUB-006/sequencediagram.md` | This is a Markdown documentation file that describes the complete end-to-end request flow for the… | — |
| `spikes/HUB-006/shim.drawio` | This is a UML sequence diagram file documenting the integration hub shim architecture. It illustr… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
