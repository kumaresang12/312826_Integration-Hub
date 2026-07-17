"""
Input validation for optional API headers (trace_id, x-transactionId, x-productCaller).

Provides both:
  - FastAPI dependency for router-level validation (returns 400 on invalid input)
  - Service-level sanitizer for outgoing headers (logs warning, falls back to defaults)
"""

import re
import uuid as _uuid

from fastapi import Header, HTTPException

from utils.locale import t

# Compiled regex patterns
_UUID_RE = re.compile(
    r"^[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$"
)
_ALPHANUM_RE = re.compile(r"^[a-zA-Z0-9_-]+$")

_PRODUCT_CALLER_MAX_LENGTH = 50


# ---------------------------------------------------------------------------
# Router-level validation (raises HTTPException 400)
# ---------------------------------------------------------------------------


def validate_trace_id(trace_id: str | None) -> str | None:
    """Validate trace_id is a valid UUID format. Returns None if not provided."""
    if not trace_id:
        return None

    trace_id = trace_id.strip()
    if not trace_id:
        return None

    if not _UUID_RE.match(trace_id):
        raise HTTPException(
            status_code=400,
            detail=t("error.invalid_trace_id"),
            headers={"x-error-code": "error.invalid_trace_id"},
        )

    return trace_id


def validate_transaction_id(transaction_id: str | None) -> str | None:
    """Validate x-transactionId is a valid UUID format. Returns None if not provided."""
    if not transaction_id:
        return None

    transaction_id = transaction_id.strip()
    if not transaction_id:
        return None

    if not _UUID_RE.match(transaction_id):
        raise HTTPException(
            status_code=400,
            detail=t("error.invalid_transaction_id"),
            headers={"x-error-code": "error.invalid_transaction_id"},
        )

    return transaction_id


def validate_product_caller(product_caller: str | None) -> str | None:
    """Validate x-productCaller is alphanumeric with hyphens/underscores, max 50 chars."""
    if not product_caller:
        return None

    product_caller = product_caller.strip()
    if not product_caller:
        return None

    if len(product_caller) > _PRODUCT_CALLER_MAX_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=t("error.product_caller_too_long", max=_PRODUCT_CALLER_MAX_LENGTH),
            headers={"x-error-code": "error.product_caller_too_long"},
        )

    if not _ALPHANUM_RE.match(product_caller):
        raise HTTPException(
            status_code=400,
            detail=t("error.invalid_product_caller"),
            headers={"x-error-code": "error.invalid_product_caller"},
        )

    return product_caller


# ---------------------------------------------------------------------------
# FastAPI dependency — use in router function signatures
# ---------------------------------------------------------------------------


async def validated_optional_headers(
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, str | None]:
    """FastAPI dependency that validates optional tracing headers.

    Usage in routers:
        from utils.validation import validated_optional_headers

        @router.get("/example")
        async def example(
            headers: dict = Depends(validated_optional_headers),
        ):
            trace_id = headers["trace_id"]
            transaction_id = headers["x_transaction_id"]
            product_caller = headers["x_product_caller"]
    """
    return {
        "trace_id": validate_trace_id(trace_id),
        "x_transaction_id": validate_transaction_id(x_transaction_id),
        "x_product_caller": validate_product_caller(x_product_caller),
    }


# ---------------------------------------------------------------------------
# Service-level sanitization (logs warning, returns safe defaults)
# ---------------------------------------------------------------------------


def sanitize_trace_id(trace_id: str | None, *, logger=None) -> str:
    """Return a valid trace_id or generate a new UUID. Logs warning if input is invalid."""
    if not trace_id:
        return str(_uuid.uuid4())

    trace_id = trace_id.strip()
    if _UUID_RE.match(trace_id):
        return trace_id

    if logger:
        logger.warning(
            "[VALIDATION] Invalid trace_id format (not UUID), generating fallback: %s",
            trace_id[:50],
        )
    return str(_uuid.uuid4())


def sanitize_transaction_id(transaction_id: str | None, *, logger=None) -> str:
    """Always generate a new transaction_id UUID for each outgoing call."""
    return str(_uuid.uuid4())


def sanitize_product_caller(product_caller: str | None, *, default: str = "integration-hub", logger=None) -> str:
    """Return a valid product_caller or the default. Logs warning if input is invalid."""
    if not product_caller:
        return default

    product_caller = product_caller.strip()
    if not product_caller:
        return default

    if len(product_caller) > _PRODUCT_CALLER_MAX_LENGTH or not _ALPHANUM_RE.match(product_caller):
        if logger:
            logger.warning(
                "[VALIDATION] Invalid x-productCaller format, using default '%s': %s",
                default,
                product_caller[:50],
            )
        return default

    return product_caller
