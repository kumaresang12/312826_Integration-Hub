# `POST` `/v1/a2a/match/skills`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills`_

**Find agents that match the specified skill requirements.**

This is useful for task routing - given a set of required skills,
    find the best-matching agents.

**Tags:** `v1`

## Request body

Type: [`SkillMatchRequest`](../../data-model/skillmatchrequest.md)

| Field | Type | Required |
|---|---|---|
| `skills` | `List[str]` | yes |
| `inputModes` | `Optional[List[str]]` | no |
| `outputModes` | `Optional[List[str]]` | no |
| `requireAll` | `bool` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`SkillMatchResult`](../../data-model/skillmatchresult.md) | Successful response |

---

See also: [Sequence flow](../../flows/post__v1_a2a_match_skills.md) — call-graph walk from this handler with participant attribution.
