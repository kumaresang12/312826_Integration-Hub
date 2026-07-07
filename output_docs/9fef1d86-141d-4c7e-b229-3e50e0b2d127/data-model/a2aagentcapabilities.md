# Entity — `A2AAgentCapabilities`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_A2AAgentCapabilities plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  A2AAgentCapabilities {
    boolean streaming
    boolean pushNotifications
    boolean stateTransitionHistory
    boolean extendedAgentCard
    string extensions
  }
  A2AAgentCard {
    string name
    string description
    string agentId
    string version
    string supportedInterfaces
    string url
    string provider
    string capabilities
  }
  A2AAgentCard }o--|| A2AAgentCapabilities : capabilities
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `streaming` | `bool` | yes | — | — | — |
| `pushNotifications` | `bool` | yes | — | — | — |
| `stateTransitionHistory` | `bool` | yes | — | — | — |
| `extendedAgentCard` | `bool` | yes | — | — | — |
| `extensions` | `List[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `capabilities` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
