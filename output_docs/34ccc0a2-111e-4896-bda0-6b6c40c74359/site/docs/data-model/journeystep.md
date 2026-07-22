# Entity — `JourneyStep`

_Source: `spikes/HUB-002/mcp-server/schemas.py:15` · Qualified name: `spikes/HUB-002/mcp-server/schemas.py::JourneyStep` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_JourneyStep plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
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
  JourneyDefinition {
    string name
    string description
    string steps
    string metadata
  }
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
  CompiledJourney }o--|| JourneyStep : steps_by_id
  JourneyDefinition ||--o{ JourneyStep : steps
  JourneyManifest ||--o{ JourneyStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `action` | `str` | yes | — | — | — |
| `config` | `Optional[Dict[str, Any]]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [CompiledJourney](compiledjourney.md) via `steps_by_id` (many → 1) — `spikes/HUB-003/compiler/models.py`
- [JourneyDefinition](journeydefinition.md) via `steps` (1 → many) — `spikes/HUB-002/mcp-server/schemas.py`
- [JourneyManifest](journeymanifest.md) via `steps` (1 → many) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
