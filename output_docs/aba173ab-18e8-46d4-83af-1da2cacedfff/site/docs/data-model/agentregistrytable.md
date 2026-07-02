# Entity — `AgentRegistryTable`

_Source: `src/reinvention_ai_integration_hub/tenantconfig/database.py:95` · Qualified name: `src/reinvention_ai_integration_hub/tenantconfig/database.py::AgentRegistryTable` · Persistence: persisted (📦)_

**Annotations:** `sqlalchemy`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent_id` | `String(100` | no | — | — | — |
| `tenant_id` | `String(100` | no | — | — | — |
| `agent_name` | `String(255` | no | — | — | — |
| `display_name` | `String(255` | no | — | — | — |
| `agent_type` | `String(50` | no | — | — | — |
| `provider` | `String(100` | no | — | — | — |
| `url` | `String(500` | no | — | — | — |
| `protocol_version` | `String(50` | no | — | — | — |
| `agent_card` | `JSONB` | yes | — | — | — |
| `runtime` | `JSONB` | yes | — | — | — |
| `skills` | `JSONB` | yes | — | — | — |
| `supported_input_modes` | `ARRAY(Text` | no | — | — | — |
| `supported_output_modes` | `ARRAY(Text` | no | — | — | — |
| `description` | `Text` | yes | — | — | — |
| `version` | `String(50` | no | — | — | — |
| `tags` | `ARRAY(Text` | no | — | — | — |
| `namespace` | `String(100` | no | — | — | — |
| `dependencies` | `ARRAY(Text` | no | — | — | — |
| `agent_metadata` | `JSONB` | no | — | — | — |
| `marketplace_info` | `JSONB` | yes | — | — | — |
| `status` | `String(50` | no | — | — | — |
| `is_active` | `Boolean` | no | — | — | — |
| `enabled` | `Boolean` | no | — | — | — |
| `registered_at` | `DateTime` | yes | — | — | — |
| `last_executed_at` | `DateTime` | yes | — | — | — |
| `created_at` | `DateTime` | no | — | — | — |
| `updated_at` | `DateTime` | no | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
