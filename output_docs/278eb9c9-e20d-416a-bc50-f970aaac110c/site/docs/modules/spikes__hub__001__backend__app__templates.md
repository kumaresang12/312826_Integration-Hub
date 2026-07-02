# Module — `spikes/HUB-001/backend/app/templates`

_Domain hint: `Workflow/plan templating for a plan-execution or orchestration hub`_

## Responsibility

Provides pre-configured plan template factories that produce standardized, schema-conforming plan structures with predefined steps and metadata (e.g., data processing workflows). Currently isolated in the dependency graph, this module serves as a self-contained source of canned plan blueprints intended to be consumed by plan creation or orchestration layers.

## Public surface

- `get_data_processing_template`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/templates/plan_templates.py` | This file provides template functions for creating pre-configured plan structures. It generates s… | `get_data_processing_template` |

---

See also: [Modules index](index.md) — every module in this run.
