"""Build Enterprise Memory request headers for Ask AI.

Resolves the EM bearer token via the shared ``resolve_em_token`` helper (OBO
exchange from the caller's token, or ``EM_STATIC_TOKEN`` fallback) and attaches
the standard tracing headers used across Integration Hub.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def build_em_headers(
    tenant_id: str,
    subject_token: str | None = None,
    trace_id: str | None = None,
    transaction_id: str | None = None,
    product_caller: str | None = None,
) -> dict[str, str]:
    """Return headers for an Enterprise Memory search request."""
    from Common_Utility.reinvention_ai_auth_shim.keycloak import resolve_em_token
    from Common_Utility.Utils.validation import (
        sanitize_product_caller,
        sanitize_trace_id,
        sanitize_transaction_id,
    )

    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "tenant-id": tenant_id,
        "x-productCaller": sanitize_product_caller(product_caller, logger=logger),
        "x-transactionId": sanitize_transaction_id(transaction_id, logger=logger),
        "trace-id": sanitize_trace_id(trace_id, logger=logger),
    }

    em_token = resolve_em_token(subject_token)
    if em_token:
        headers["authorization"] = f"Bearer {em_token}"
    else:
        logger.warning("[ASKAI_EM] no EM token resolved — request will be unauthenticated")

    return headers
