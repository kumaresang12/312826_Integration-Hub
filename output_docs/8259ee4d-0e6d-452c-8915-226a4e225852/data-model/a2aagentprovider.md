# Entity — `A2AAgentProvider`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_A2AAgentProvider plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  A2AAgentProvider {
    string organization
    string url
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
  A2AAgentCard }o--|| A2AAgentProvider : provider
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `organization` | `str` | yes | — | — | — |
| `url` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `provider` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
