# Entity — `ResolvedAgent`

_Source: `src/execution_service/executor/models.py:150` · Qualified name: `src/execution_service/executor/models.py::ResolvedAgent` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ResolvedAgent plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ResolvedAgent {
    string agent_id
    string agent_name
    string agent_type
    string provider
    string url
    string agent_card
    string runtime
    string marketplace_info
  }
  StepContext {
    string step
    string agent
    string tenant_id
    string execution_id
    string previous_results
    string caller_token
    string metadata
  }
  StepContext }o--|| ResolvedAgent : agent
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent_id` | `str` | yes | — | — | — |
| `agent_name` | `str` | yes | — | — | — |
| `agent_type` | `str` | yes | — | — | — |
| `provider` | `str` | yes | — | — | — |
| `url` | `str | None` | yes | — | — | — |
| `agent_card` | `dict[str, Any] | None` | yes | — | — | — |
| `runtime` | `dict[str, Any] | None` | yes | — | — | — |
| `marketplace_info` | `dict[str, Any]` | yes | — | — | — |
| `agent_metadata` | `dict[str, Any]` | yes | — | — | — |
| `api_base` | `str | None` | yes | — | — | — |
| `api_endpoint` | `str | None` | yes | — | — | — |
| `config` | `dict[str, Any]` | yes | — | — | — |
| `skills` | `list[dict[str, Any]]` | yes | — | — | — |
| `supported_input_modes` | `list[str]` | yes | — | — | — |
| `supported_output_modes` | `list[str]` | yes | — | — | — |
| `description` | `str | None` | yes | — | — | — |
| `version` | `str` | yes | — | — | — |
| `is_active` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [StepContext](stepcontext.md) via `agent` (many → 1) — `src/execution_service/executor/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
