# Entity — `AgentCard`

_Source: `src/reinvention_ai_integration_hub/models/agent_registry.py:74` · Qualified name: `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentCard` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgentCard plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentCard {
    string name
    string description
    string url
    string version
    string documentationUrl
    string capabilities
    string defaultInputModes
    string defaultOutputModes
  }
  AgentCapabilities {
    boolean streaming
    boolean pushNotifications
    boolean stateTransitionHistory
  }
  AgentCard }o--|| AgentCapabilities : capabilities
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `name` | `str` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `url` | `Optional[str]` | yes | — | — | — |
| `version` | `str` | yes | — | — | — |
| `documentationUrl` | `Optional[str]` | yes | — | — | — |
| `capabilities` | `Optional[AgentCapabilities]` | yes | — | — | [AgentCapabilities](agentcapabilities.md) (many → 1) |
| `defaultInputModes` | `List[str]` | yes | — | — | — |
| `defaultOutputModes` | `List[str]` | yes | — | — | — |

## Outbound relations

- `capabilities` → [AgentCapabilities](agentcapabilities.md) (many → 1) — `src/reinvention_ai_integration_hub/models/agent_registry.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
