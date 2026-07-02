# Entity — `HybridAgentMatcherResult`

_Source: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:125` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherResult` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_HybridAgentMatcherResult plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  HybridAgentMatcherResult {
    string matches
    string raw_llm_response
    string inferred_skills_map
  }
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
  HybridAgentMatcherResult ||--o{ StepAgentMatch : matches
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `matches` | `List[StepAgentMatch]` | no | — | — | [StepAgentMatch](stepagentmatch.md) (1 → many) |
| `raw_llm_response` | `str` | no | — | — | — |
| `inferred_skills_map` | `Dict[str, List[str]]  # step_number -> skills` | no | — | — | — |

## Outbound relations

- `matches` → [StepAgentMatch](stepagentmatch.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
