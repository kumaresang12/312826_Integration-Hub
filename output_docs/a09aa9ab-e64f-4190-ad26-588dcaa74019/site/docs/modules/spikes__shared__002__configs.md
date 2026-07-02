# Module — `spikes/SHARED-002/configs`

_Domain hint: `Journey orchestration / tenant-scoped event processing (test fixtures)`_

## Responsibility

Provides static configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file containing a tenant identifier, an action type, and a payload message used as sample input for journey-related operations. The module is isolated in the dependency graph, indicating it is consumed indirectly (e.g., loaded at runtime) rather than imported.

## Public surface

- `sample_journey.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/sample_journey.json` | Configuration file containing sample journey data for testing purposes, defining a tenant identif… | — |

---

See also: [Modules index](index.md) — every module in this run.
