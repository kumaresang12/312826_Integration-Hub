# Module — `spikes/SHARED-002/configs`

_Domain hint: `Customer journey / event-driven messaging configuration fixtures`_

## Responsibility

Holds sample configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file that models a journey request payload (tenant identifier, action type, and message/timestamp fields) usable for manual testing or as a reference request shape. The module is isolated in the dependency graph, indicating it is consumed externally (e.g., via CLI invocation or manual loading) rather than imported by other Python modules.

## Public surface

- `sample_journey.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/sample_journey.json` | Provides a sample JSON configuration file for testing journey requests. Contains a complete reque… | — |

---

See also: [Modules index](index.md) — every module in this run.
