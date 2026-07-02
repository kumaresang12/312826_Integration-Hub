# Entity — `TemporalConfig`

_Source: `spikes/HUB-003/temporal_executor/config.py:9` · Qualified name: `spikes/HUB-003/temporal_executor/config.py::TemporalConfig` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `host` | `str` | yes | — | — | — |
| `port` | `int` | yes | — | — | — |
| `namespace` | `str` | yes | — | — | — |
| `task_queue` | `str` | yes | — | — | — |
| `workflow_timeout` | `int` | yes | — | — | — |
| `activity_timeout` | `int` | yes | — | — | — |
| `retry_policy_max_attempts` | `int` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
