# Module — `spikes/HUB-001` (LLD)

The `spikes/HUB-001` module is an isolated infrastructure spike with zero fan-in and zero fan-out—it exists to validate Temporal's suitability as the platform's durable workflow engine, concentrating on cluster deployment mechanics and multi-tenant namespace isolation. Its public surface exposes `docker-compose-temporal.yaml` (which brings up a local stack including the Temporal server, admin-tools, UI, PostgreSQL, and three pre-wired tenant workers), `register-namespaces.ps1` (a PowerShell script that provisions per-tenant namespaces by shelling out to `tctl` and `kubectl`), and two documentation artifacts (`README.md` and `IMPLEMENTATION_VERIFICATION.md`) that together capture deployment instructions, verification steps, and evidence against acceptance criteria.

Because this is a spike module, its collaborators—`temporalio/auto-setup`, `temporalio/admin-tools`, `temporalio/ui`, `postgres`, `kubectl`, and `tctl`—are external tools and container images rather than other modules in the codebase. No dependency modules or dependent modules exist; the spike produces deployment patterns and verified configurations intended for adoption in production modules, but it does not integrate directly into the runtime dependency graph. This isolation is deliberate: spikes prove feasibility without coupling to evolving product code.

For a file-level inventory and line-by-line purpose annotations, consult the **Codebase Guide** entry for `spikes/HUB-001`, which enumerates all five files and their individual roles in the validation experiment.

_Domain hint: `Temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)`_

## Responsibility

Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platform, focusing on cluster deployment and multi-tenancy. It bundles a `docker-compose-temporal.yaml` local stack (Temporal server, admin-tools, UI, PostgreSQL, and three tenant workers), a PowerShell script `register-namespaces.ps1` for provisioning per-tenant namespaces via `tctl`/`kubectl`, and documentation (`README.md`, `IMPLEMENTATION_VERIFICATION.md`) covering deployment, verification steps, and acceptance-criteria evidence. It is a standalone module with no code fan-in/fan-out — its outputs are deployment artifacts and verified patterns to be adopted elsewhere.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 4 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/.gitignore` | This is a .gitignore file that specifies which files and directories should be excluded from vers… | — |
| `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md` | This markdown document verifies the implementation status of HUB-001 (Temporal Cluster Deployment… | `implementation_status_report`, `verification_commands`, `resource_requirements_documentation` |
| `spikes/HUB-001/README.md` | This README file documents the HUB-001 experiment, which validates Temporal's durability and mult… | `deployment_instructions`, `test_commands`, `verification_procedures` |
| `spikes/HUB-001/docker-compose-temporal.yaml` | Defines a Docker Compose configuration for orchestrating a complete Temporal workflow environment… | `temporal`, `temporal-admin-tools`, `temporal-ui`, … (+4) |
| `spikes/HUB-001/register-namespaces.ps1` | PowerShell script that registers Temporal tenant namespaces by executing tctl commands via kubect… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
