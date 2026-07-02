# Entity — `JourneyDefinition`

_Source: `spikes/HUB-002/mcp-server/schemas.py:24` · Qualified name: `spikes/HUB-002/mcp-server/schemas.py::JourneyDefinition` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_JourneyDefinition plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  JourneyDefinition {
    string name
    string description
    string steps
    string metadata
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyDefinition ||--o{ JourneyStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `name` | `str` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `steps` | `List[JourneyStep]` | yes | — | — | [JourneyStep](journeystep.md) (1 → many) |
| `metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |

## Outbound relations

- `steps` → [JourneyStep](journeystep.md) (1 → many) — `spikes/HUB-002/mcp-server/schemas.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/api/journey/compile](../api-reference/routes/post__api_journey_compile.md) | request body | `spikes/HUB-002/rest-api/server.py:45` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
