# Entity — `DelegatedTask`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:136` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py::DelegatedTask` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_DelegatedTask plus 4 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
  TaskArtifact {
    string id
    string name
    string mimeType
    string data
    string metadata
  }
  DelegatedTask }o--|| A2AAgentCard : agent_card
  DelegatedTask }o--|| TaskRequirements : requirements
  DelegatedTask ||--o{ TaskMessage : messages
  DelegatedTask ||--o{ TaskArtifact : artifacts
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `task_id` | `str` | no | — | — | — |
| `agent_id` | `str` | no | — | — | — |
| `agent_card` | `A2AAgentCard` | no | — | — | [A2AAgentCard](a2aagentcard.md) (many → 1) |
| `requirements` | `TaskRequirements` | no | — | — | [TaskRequirements](taskrequirements.md) (many → 1) |
| `state` | `TaskState` | yes | — | — | — |
| `state_history` | `List[Dict[str, Any]]` | yes | — | — | — |
| `messages` | `List[TaskMessage]` | yes | — | — | [TaskMessage](taskmessage.md) (1 → many) |
| `artifacts` | `List[TaskArtifact]` | yes | — | — | [TaskArtifact](taskartifact.md) (1 → many) |
| `error` | `Optional[str]` | yes | — | — | — |
| `created_at` | `datetime` | yes | — | — | — |
| `updated_at` | `datetime` | yes | — | — | — |
| `completed_at` | `Optional[datetime]` | yes | — | — | — |

## Outbound relations

- `agent_card` → [A2AAgentCard](a2aagentcard.md) (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- `requirements` → [TaskRequirements](taskrequirements.md) (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- `messages` → [TaskMessage](taskmessage.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- `artifacts` → [TaskArtifact](taskartifact.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
