# Entity — `SecurityScheme`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:60` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SecurityScheme` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_SecurityScheme plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  SecurityScheme {
    string type
    string description
    string name
    string in_
    string scheme
    string bearer_format
    string flows
    string openid_connect_url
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
  A2AAgentCard }o--|| SecurityScheme : securitySchemes
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `type` | `SecuritySchemeType` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `name` | `Optional[str]` | yes | — | — | — |
| `in_` | `Optional[AuthLocation]` | yes | — | — | — |
| `scheme` | `Optional[str]` | yes | — | — | — |
| `bearer_format` | `Optional[str]` | yes | — | — | — |
| `flows` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `openid_connect_url` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `securitySchemes` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
