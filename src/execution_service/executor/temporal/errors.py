"""
Temporal Error Classification Utility

Classifies step execution failures as retryable or non-retryable so that
the Temporal adapter layer (activities.py) can raise the correct
ApplicationFailure type, enabling Temporal's built-in RetryPolicy to
trigger for transient errors and stop immediately for deterministic ones.

Design:
  - Priority 1: extract an HTTP status code from the error string and look it
    up in the known-good / known-bad tables.
  - Priority 2: scan the error string for well-known transient substrings
    (timeout, connection, etc.).
  - Default: treat as non-retryable to avoid silently retrying unknown errors.

ApplicationFailure type strings emitted:
  - Retryable   → type="RetryableStepError"
  - Non-retryable → type="NonRetryableStepError"
These strings must match the `non_retryable_error_types` list in workflow.py.
"""

import re

# ── HTTP status code classification ─────────────────────────────────────────
# Retryable: transient infrastructure / rate-limiting errors where retrying
# after a backoff has a reasonable chance of succeeding.
RETRYABLE_HTTP_CODES: frozenset[int] = frozenset(
    {
        307,  # Temporary Redirect — often canonicalization / proxy rewrite
        308,  # Permanent Redirect — canonicalization / proxy rewrite
        429,  # Too Many Requests — rate limiting
        500,  # Internal Server Error — transient backend fault
        502,  # Bad Gateway — upstream proxy issue
        503,  # Service Unavailable — agent temporarily down
        504,  # Gateway Timeout — network / infra flap (primary failing case)
        507,  # Insufficient Storage — transient resource exhaustion
        509,  # Bandwidth Limit Exceeded — transient
    }
)

# Non-retryable: deterministic client errors where retrying will never succeed.
NON_RETRYABLE_HTTP_CODES: frozenset[int] = frozenset(
    {
        400,  # Bad Request — malformed input
        401,  # Unauthorized — credential issue
        403,  # Forbidden — permission denied
        404,  # Not Found — agent endpoint wrong
        405,  # Method Not Allowed — wrong HTTP verb
        409,  # Conflict — duplicate / state conflict
        410,  # Gone — resource permanently removed
        422,  # Unprocessable Entity — validation error
    }
)

# ── Substring-based transient error patterns ────────────────────────────────
# Checked (case-insensitive) when no HTTP status code is found in the error string.
RETRYABLE_ERROR_SUBSTRINGS: tuple[str, ...] = (
    "timeout",  # aiohttp.ServerTimeoutError, requests.Timeout, asyncio.TimeoutError
    "timed out",  # alternate phrasing
    "connection",  # aiohttp.ClientConnectionError, requests.ConnectionError
    "connect call failed",  # low-level socket errors
    "temporarily unavailable",
    "service unavailable",
    "reset by peer",  # TCP RST during long-running calls
    "broken pipe",  # socket broken mid-transfer
    "eof occurred",  # aiohttp EOF on incomplete response
    "too many requests",  # textual 429 equivalent
)

# ── HTTP status code extraction pattern ─────────────────────────────────────
# Matches the leading status code in common error string formats:
#   "504, message='Gateway Time-out', url='...'"   (aiohttp.ClientResponseError)
#   "504 Gateway Timeout"
#   "HTTP Error 504: Gateway Timeout"
_HTTP_STATUS_RE = re.compile(
    r"(?:HTTP(?:\s+Error)?\s+)?(\d{3})(?:[,\s]|$)",
    re.IGNORECASE,
)


def _extract_http_status(error: str) -> int | None:
    """
    Extract the first 3-digit HTTP status code from an error message string.

    Returns None if no recognisable status code is found.
    """
    match = _HTTP_STATUS_RE.search(error)
    if match:
        code = int(match.group(1))
        # Only treat 4xx and 5xx as HTTP status codes; ignore other 3-digit numbers.
        if 400 <= code <= 599:
            return code
    return None


def classify_step_failure(
    error: str | None,
    error_type: str | None,
) -> tuple[bool, str]:
    """
    Classify a step execution failure as retryable or non-retryable.

    Args:
        error:      The error message string from StepResult.error.
        error_type: The error class name from StepResult.metadata["error_type"].

    Returns:
        (is_retryable, human_readable_reason)

    Decision priority:
        1. Known HTTP status code in the error string → use code table.
        2. Known transient substring in the error string → retryable.
        3. Unknown error → non-retryable (safe default; don't silently retry).
    """
    if not error:
        return False, "unknown error (empty error message)"

    error_lower = error.lower()

    # ── Priority 1: HTTP status code table ──────────────────────────────────
    status_code = _extract_http_status(error)
    if status_code is not None:
        if status_code in RETRYABLE_HTTP_CODES:
            return True, f"HTTP {status_code} — transient infrastructure error"
        if status_code in NON_RETRYABLE_HTTP_CODES:
            return False, f"HTTP {status_code} — deterministic client error, retry won't help"
        # Unrecognised 4xx/5xx — be conservative, treat as non-retryable
        return False, f"HTTP {status_code} — unrecognised status, treating as non-retryable"

    # ── Priority 2: transient error substrings ───────────────────────────────
    for substring in RETRYABLE_ERROR_SUBSTRINGS:
        if substring in error_lower:
            return True, f"transient error pattern '{substring}' detected in error message"

    # ── Priority 3: safe default ─────────────────────────────────────────────
    return False, f"unknown error type '{error_type or 'unspecified'}' — treating as non-retryable"
