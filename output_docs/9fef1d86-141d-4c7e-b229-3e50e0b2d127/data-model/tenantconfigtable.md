# Entity — `TenantConfigTable`

_Source: `src/reinvention_ai_integration_hub/tenantconfig/database.py:47` · Qualified name: `src/reinvention_ai_integration_hub/tenantconfig/database.py::TenantConfigTable` · Persistence: persisted (📦)_

**Annotations:** `sqlalchemy`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `String` | no | yes | — | — |
| `tenant_name` | `String` | no | — | — | — |
| `litellm_proxy_url` | `String` | no | — | — | — |
| `litellm_api_key` | `String` | yes | — | — | — |
| `llm_cache_config` | `JSONB` | yes | — | — | — |
| `mcp_server_urls` | `String` | no | — | — | — |
| `mcp_allowed_tools` | `String` | yes | — | — | — |
| `enable_fallback_agent` | `Boolean` | no | — | — | — |
| `fallback_agent_id` | `String(100` | no | — | — | — |
| `enable_secondary_agents` | `Boolean` | no | — | — | — |
| `max_secondary_agents` | `Integer` | no | — | — | — |
| `agentic_mode_enabled` | `Boolean` | no | — | — | — |
| `max_agentic_iterations` | `Integer` | no | — | — | — |
| `tools_requiring_approval` | `String` | yes | — | — | — |
| `allowed_models` | `String` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
