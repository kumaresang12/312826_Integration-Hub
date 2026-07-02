# Entity — `Edge`

_Source: `spikes/HUB-003/compiler/models.py:75` · Qualified name: `spikes/HUB-003/compiler/models.py::Edge` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_Edge plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  Edge {
    string source
    string target
    string condition
    string label
  }
  CompiledJourney {
    string id
    string name
    string version
    string type
    string description
    string entry_step_id
    string steps_by_id
    string edges
  }
  CompiledJourney ||--o{ Edge : edges
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `source` | `str` | yes | — | — | — |
| `target` | `str` | yes | — | — | — |
| `condition` | `Optional[str]` | yes | — | — | — |
| `label` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [CompiledJourney](compiledjourney.md) via `edges` (1 → many) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
