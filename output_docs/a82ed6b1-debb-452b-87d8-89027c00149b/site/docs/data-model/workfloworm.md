# Entity — `WorkflowORM`

_Source: `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:24` · Qualified name: `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py::WorkflowORM` · Persistence: persisted (📦)_

**Annotations:** `sqlalchemy`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `String(64` | no | — | — | — |
| `tenant_id` | `String(100` | no | — | — | — |
| `goal` | `Text` | no | — | — | — |
| `state` | `String(50` | no | — | — | — |
| `plan` | `JSONB` | yes | — | — | — |
| `pending_questions_xml` | `Text` | yes | — | — | — |
| `clarification_answers` | `Text` | yes | — | — | — |
| `tool_call_log` | `JSONB` | no | — | — | — |
| `retry_count` | `Integer` | no | — | — | — |
| `clarification_round` | `Integer` | no | — | — | — |
| `execution_payload` | `JSONB` | yes | — | — | — |
| `created_at` | `TIMESTAMP` | no | — | — | — |
| `updated_at` | `TIMESTAMP` | no | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
