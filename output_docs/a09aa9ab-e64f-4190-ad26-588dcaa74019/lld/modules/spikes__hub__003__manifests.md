# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module carries responsibility for providing reference JSON journey manifests that demonstrate four canonical workflow topologies: linear pipelines, conditional branching, human-in-the-loop approval gates, and retry/looping constructs. Each file—`linear_example.json`, `branching_example.json`, `hitl_example.json`, and `looping_example.json`—acts as a declarative specification sample for an orchestration engine, encoding step sequences, error-handling clauses, timeout thresholds, artifact passing, and control-flow primitives. This module exists purely as test or demo data within the HUB-003 spike, establishing a vocabulary for journey definitions before the engine itself is implemented.

With zero fan-in and zero fan-out, `spikes/HUB-003/manifests` is a true leaf module: no other module depends on it, and it imports nothing. The public surface exports all four JSON files directly, which typically signals that these manifests are intended to be read by an external runner or test harness rather than consumed programmatically by other modules. This isolation makes the module safe to evolve or remove without coupling concerns, though it also means changes to the manifest schema must be synchronized manually with any consumer that interprets them.

For a complete list of the four JSON files and their individual purposes, consult the Codebase Guide entry for `spikes/HUB-003/manifests`.

_Domain hint: `Workflow/journey orchestration (CI/CD pipeline manifests)`_

## Responsibility

Provides example JSON journey manifests for the HUB-003 spike, illustrating four canonical workflow topologies: linear pipelines (`linear_example.json`), conditional branching (`branching_example.json`), human-in-the-loop approvals (`hitl_example.json`), and retry/looping constructs (`looping_example.json`). These manifests serve as reference fixtures or specification samples for a journey/workflow orchestration engine, defining step sequences, error handling, timeouts, artifacts, and control-flow patterns. As an isolated module with no code dependencies, it acts purely as declarative test/demo data.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | This file is a JSON manifest that defines a branching workflow journey. It specifies a process th… | `branching journey manifest data` |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a JSON manifest for a human-in-the-loop (HITL) deployment journey that requires manual ap… | `hitl journey manifest data` |
| `spikes/HUB-003/manifests/linear_example.json` | This JSON manifest file defines a linear workflow journey that orchestrates a sequence of steps:… | `linear journey manifest data` |
| `spikes/HUB-003/manifests/looping_example.json` | This JSON manifest file defines a looping journey configuration that implements a retry mechanism… | `looping journey manifest data` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
