# Module — `spikes/HUB-001/backend/app/templates`

_Domain hint: `Workflow / plan template scaffolding for data processing pipelines`_

## Responsibility

Provides pre-configured plan template factories that generate structured plan schemas (with steps, delays, and metadata) for standardized data processing workflows. Currently isolated in the dependency graph with no known internal consumers or dependencies, suggesting it is either a utility staged for future integration or invoked dynamically.

## Public surface

- `get_data_processing_template`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/templates/plan_templates.py` | This file provides template generation functions for creating structured plan schemas. It generat… | `get_data_processing_template` |

---

See also: [Modules index](index.md) — every module in this run.
