# Entity — `JourneyStep`

_Source: `spikes/HUB-003/compiler/models.py:38` · Qualified name: `spikes/HUB-003/compiler/models.py::JourneyStep` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_JourneyStep plus 6 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  JourneyStep {
    string id
    string name
    string kind
    string tool
    string params
    string next
    string on_error
    string conditions
  }
  StepConditions {
    string on_success
    string on_failure
    string switch
  }
  StepLoop {
    string mode
    string condition
    string collection
    int maxIterations
  }
  StepHuman {
    string role
    string approvalType
    string timeout
    string fallback
    string formSchema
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
  JourneyStep }o--|| StepConditions : conditions
  JourneyStep }o--|| StepLoop : loop
  JourneyStep }o--|| StepHuman : human
  CompiledJourney }o--|| JourneyStep : steps_by_id
  JourneyDefinition ||--o{ JourneyStep : steps
  JourneyManifest ||--o{ JourneyStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `kind` | `Literal["task", "human"]` | yes | — | — | — |
| `tool` | `Optional[str]` | yes | — | — | — |
| `params` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `next` | `Optional[str]` | yes | — | — | — |
| `on_error` | `Optional[str]` | yes | — | — | — |
| `conditions` | `Optional[StepConditions]` | yes | — | — | [StepConditions](stepconditions.md) (many → 1) |
| `loop` | `Optional[StepLoop]` | yes | — | — | [StepLoop](steploop.md) (many → 1) |
| `human` | `Optional[StepHuman]` | yes | — | — | [StepHuman](stephuman.md) (many → 1) |

## Outbound relations

- `conditions` → [StepConditions](stepconditions.md) (many → 1) — `spikes/HUB-003/compiler/models.py`
- `loop` → [StepLoop](steploop.md) (many → 1) — `spikes/HUB-003/compiler/models.py`
- `human` → [StepHuman](stephuman.md) (many → 1) — `spikes/HUB-003/compiler/models.py`

## Inbound relations

- [CompiledJourney](compiledjourney.md) via `steps_by_id` (many → 1) — `spikes/HUB-003/compiler/models.py`
- [JourneyDefinition](journeydefinition.md) via `steps` (1 → many) — `spikes/HUB-002/mcp-server/schemas.py`
- [JourneyManifest](journeymanifest.md) via `steps` (1 → many) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
