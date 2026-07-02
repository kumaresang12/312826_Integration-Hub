# Entity — `SupportedInterface`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:171` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_SupportedInterface plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  SupportedInterface {
    string url
    string protocolBinding
    string protocolVersion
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
  A2AAgentCard ||--o{ SupportedInterface : supportedInterfaces
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `url` | `str` | yes | — | — | — |
| `protocolBinding` | `ProtocolBinding` | yes | — | — | — |
| `protocolVersion` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `supportedInterfaces` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
