# `GET` `/example`

_Source: `src/reinvention_ai_integration_hub/utils/validation.py:103` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers`_

**FastAPI dependency that validates optional tracing headers.**

Usage in routers:
        from utils.validation import validated_optional_headers

        @router.get("/example")
        async def example(
            headers: dict = Depends(validated_optional_headers),
        ):
            trace_id = headers["trace_id"]
            transaction_id = headers["x_transaction_id"]
            product_caller = headers["x_product_caller"]

**Tags:** `example`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `dict[str, str | None]` | Successful response |

---

See also: [Sequence flow](../../flows/get__example.md) — call-graph walk from this handler with participant attribution.
