# Entity — `AgentCapabilities`

_Source: `src/reinvention_ai_integration_hub/models/agent_registry.py:62` · Qualified name: `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentCapabilities` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgentCapabilities plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentCapabilities {
    boolean streaming
    boolean pushNotifications
    boolean stateTransitionHistory
  }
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
  AgentCard }o--|| AgentCapabilities : capabilities
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `streaming` | `bool` | yes | — | — | — |
| `pushNotifications` | `bool` | yes | — | — | — |
| `stateTransitionHistory` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [AgentCard](agentcard.md) via `capabilities` (many → 1) — `src/reinvention_ai_integration_hub/models/agent_registry.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
