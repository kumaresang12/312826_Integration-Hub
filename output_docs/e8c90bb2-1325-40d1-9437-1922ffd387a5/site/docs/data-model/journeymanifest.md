# Entity — `JourneyManifest`

_Source: `spikes/HUB-003/compiler/models.py:52` · Qualified name: `spikes/HUB-003/compiler/models.py::JourneyManifest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_JourneyManifest plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  JourneyManifest {
    string id
    string name
    string version
    string description
    string type
    string inputs
    string outputs
    string metadata
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyManifest ||--o{ JourneyStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `version` | `str` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `type` | `Literal["linear", "branching", "looping", "hitl"]` | yes | — | — | — |
| `inputs` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `outputs` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `entry` | `Optional[str]` | yes | — | — | — |
| `steps` | `List[JourneyStep]` | yes | — | — | [JourneyStep](journeystep.md) (1 → many) |

## Outbound relations

- `steps` → [JourneyStep](journeystep.md) (1 → many) — `spikes/HUB-003/compiler/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
