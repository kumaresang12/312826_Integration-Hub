# Entity — `AgentCardSignature`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:192` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentCardSignature` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgentCardSignature plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentCardSignature {
    string algorithm
    string keyId
    string signature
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
  A2AAgentCard ||--o{ AgentCardSignature : signatures
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `algorithm` | `str` | yes | — | — | — |
| `keyId` | `str` | yes | — | — | — |
| `signature` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `signatures` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
