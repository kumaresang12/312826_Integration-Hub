# `POST` `/{journey_id}/plan/attach`

_Source: `src/execution_service/routers/planning.py:31` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::attach_plan`_

**Attach plan + execution payload to the journey and advance to PLAN_READY.**

Body:
      plan: dict          — validated plan object
      execution_payload:  — agent-matching payload (matches list)

**Tags:** `plan`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `body` | `query` | `dict[str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `dict[str, Any]` | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__journey_id_plan_attach.md) — call-graph walk from this handler with participant attribution.
