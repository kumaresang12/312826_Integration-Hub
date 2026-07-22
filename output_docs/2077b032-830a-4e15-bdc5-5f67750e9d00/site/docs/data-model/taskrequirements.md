# Entity — `TaskRequirements`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py::TaskRequirements` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_TaskRequirements plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  TaskRequirements {
    string description
    string required_skills
    string preferred_skills
    string input_modes
    string output_modes
    boolean requires_streaming
    boolean requires_push_notifications
    boolean requires_state_history
  }
  DelegatedTask {
    string task_id
    string agent_id
    string agent_card
    string requirements
    string state
    string state_history
    string messages
    string artifacts
  }
  DelegatedTask }o--|| TaskRequirements : requirements
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `description` | `str` | no | — | — | — |
| `required_skills` | `List[str]` | yes | — | — | — |
| `preferred_skills` | `List[str]` | yes | — | — | — |
| `input_modes` | `List[str]` | yes | — | — | — |
| `output_modes` | `List[str]` | yes | — | — | — |
| `requires_streaming` | `bool` | yes | — | — | — |
| `requires_push_notifications` | `bool` | yes | — | — | — |
| `requires_state_history` | `bool` | yes | — | — | — |
| `preferred_providers` | `List[str]` | yes | — | — | — |
| `tags` | `List[str]` | yes | — | — | — |
| `priority` | `TaskPriority` | yes | — | — | — |
| `timeout_seconds` | `int` | yes | — | — | — |
| `metadata` | `Dict[str, Any]` | yes | — | — | — |
| `expanded_keywords` | `List[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [DelegatedTask](delegatedtask.md) via `requirements` (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
