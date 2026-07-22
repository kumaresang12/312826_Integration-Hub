# Entity — `StreamContext`

_Source: `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:122` · Qualified name: `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py::StreamContext` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | no | — | — | — |
| `transaction_id` | `str | None` | yes | — | — | — |
| `product_caller` | `str | None` | yes | — | — | — |
| `model` | `str` | yes | — | — | — |
| `chat_id` | `str | None` | yes | — | — | — |
| `session_id` | `str` | yes | — | — | — |
| `start_time` | `float` | yes | — | — | — |
| `chunk_index` | `int` | yes | — | — | — |
| `total_content` | `str` | yes | — | — | — |
| `tool_call_buffer` | `dict[int, dict[str, Any]]` | yes | — | — | — |
| `tool_call_complete` | `bool` | yes | — | — | — |
| `tool_call_happened` | `bool` | yes | — | — | — |
| `journey_content` | `str` | yes | — | — | — |
| `last_tool_call` | `list[dict[str, Any]] | None` | yes | — | — | — |
| `custom_metadata` | `dict[str, Any]` | yes | — | — | — |
| `content_line_buffer` | `str` | yes | — | — | — |
| `thinking_line_buffer` | `str` | yes | — | — | — |
| `content_block_types` | `dict[int, str]` | yes | — | — | — |
| `resolved_model` | `str` | yes | — | — | — |
| `thinking_display_mode` | `str` | yes | — | — | — |
| `raw_thinking_buffer` | `str` | yes | — | — | — |
| `thinking_complete` | `bool` | yes | — | — | — |
| `thinking_status_emitted` | `bool` | yes | — | — | — |
| `conversation_title_emitted` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
