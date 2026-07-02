# Entity — `AgentDiscoveryQuery`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgentDiscoveryQuery plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentDiscoveryQuery {
    string skill
    string tags
    string inputModes
    string outputModes
    string capabilities
    string provider
  }
  AgentDiscoveryResult {
    string agents
    int total
    string query
  }
  AgentDiscoveryResult }o--|| AgentDiscoveryQuery : query
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `skill` | `Optional[str]` | yes | — | — | — |
| `tags` | `List[str]` | yes | — | — | — |
| `inputModes` | `List[str]` | yes | — | — | — |
| `outputModes` | `List[str]` | yes | — | — | — |
| `capabilities` | `Dict[str, bool]` | yes | — | — | — |
| `provider` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [AgentDiscoveryResult](agentdiscoveryresult.md) via `query` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
