# Sequence flow — `GET` `/example`

_Source: `src/reinvention_ai_integration_hub/utils/validation.py:103` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers`_

4 rendered call-graph hop(s) from `validated_optional_headers` (flow has 13 raw step(s) at depths up to 2; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: validated_optional_headers → Module: reinvention_ai_integration_hub → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_validated_optional_headers as fn: validated_optional_headers
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller

    Client->>API: GET /example
    fn_validated_optional_headers->>Module_reinvention_ai_integration_hub: example() (?)
    fn_validated_optional_headers->>fn_validate_trace_id: validate_trace_id()
    fn_validated_optional_headers->>fn_validate_transaction_id: validate_transaction_id()
    fn_validated_optional_headers->>fn_validate_product_caller: validate_product_caller()
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/utils/validation.py:93` |
| 2 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:94` |
| 3 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:95` |
| 4 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:96` |
| 5 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:103` |
| 6 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `example` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:104` |
| 7 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:105` |
| 8 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/utils/validation.py:112` |
| 9 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/utils/validation.py:113` |
| 10 | 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/utils/validation.py:114` |
| 11 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 12 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 13 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

---

See also: [API reference](../../api-reference/routes/get__example.md) — request / response schema, parameters, and OpenAPI fragment.
