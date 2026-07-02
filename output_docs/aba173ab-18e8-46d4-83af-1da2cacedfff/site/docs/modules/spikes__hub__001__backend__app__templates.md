# Module — `spikes/HUB-001/backend/app/templates`

_Domain hint: `Workflow/plan orchestration templating`_

## Responsibility

Provides predefined plan template generators that produce standardized plan structures with sequential steps for common workflows such as data processing. Each template includes proper schema fields (IDs, metadata, timestamps) ready to be consumed by plan execution or orchestration logic. Currently isolated in the dependency graph, indicating it is either a utility awaiting integration or invoked dynamically.

## Public surface

- `get_data_processing_template`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/templates/plan_templates.py` | This file provides template functions for generating standardized plan structures. It creates pre… | `get_data_processing_template` |

---

See also: [Modules index](index.md) — every module in this run.
