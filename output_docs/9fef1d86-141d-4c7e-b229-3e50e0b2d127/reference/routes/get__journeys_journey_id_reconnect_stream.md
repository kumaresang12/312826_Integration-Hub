# `GET` `/journeys/{journey_id}/reconnect/stream`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:415` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream`_

**Reconnect to an executing or completed journey and replay execution events + PPT flow.**

**Tags:** `journeys`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |

---

See also: [Sequence flow](../../flows/get__journeys_journey_id_reconnect_stream.md) — call-graph walk from this handler with participant attribution.
