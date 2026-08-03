"""Server-Sent Event builders for Ask AI.

All events follow the Integration Hub SSE convention: a JSON object serialized
as ``data: {json}\\n\\n``. Two event families are emitted alongside streamed
content, mirroring ask mode:

* ``journey_source`` — signals whether the answer is grounded in Enterprise
  Memory chunks (``eventSource="AskAI"``) or a model fallback
  (``eventSource="LLMFallback"``), plus a ``context_sufficient`` flag.
* ``askai_response`` — declares the response format so the UI can render it.
  ``format`` is one of :data:`RESPONSE_FORMATS`; currently a placeholder that
  defaults to :data:`DEFAULT_RESPONSE_FORMAT` (``"md"``) with ``json``/``chart``
  reserved for future use.
"""

from __future__ import annotations

import json
from typing import Any

# Response formats the UI may render. Only "md" is produced today; "json" and
# "chart" are reserved placeholders for future structured responses.
RESPONSE_FORMATS = ("md", "json", "chart")
DEFAULT_RESPONSE_FORMAT = "md"

# eventSource values for the source/sufficiency event.
SOURCE_ASKAI = "AskAI"
SOURCE_LLM_FALLBACK = "LLMFallback"


def _sse(payload: dict[str, Any]) -> str:
    """Serialize a payload as a single SSE ``data:`` frame."""
    return f"data: {json.dumps(payload)}\n\n"


def source_event(
    *,
    context_sufficient: bool,
    chunk_count: int,
    conversation_id: str | None = None,
    collection_id: str | None = None,
    app_id: str | None = None,
) -> str:
    """Build the source/sufficiency event (EM chunks vs LLM fallback)."""
    event_source = SOURCE_ASKAI if context_sufficient else SOURCE_LLM_FALLBACK
    payload = {
        "type": "event",
        "eventName": "journey_source",
        "eventSource": event_source,
        "data": {
            "context_sufficient": context_sufficient,
            "chunk_count": chunk_count,
            "conversation_id": conversation_id,
            "collection_id": collection_id,
            "app_id": app_id,
        },
    }
    return _sse(payload)


def response_format_event(response_format: str = DEFAULT_RESPONSE_FORMAT) -> str:
    """Build the response-format event declaring how to render the answer.

    ``response_format`` is validated against :data:`RESPONSE_FORMATS`; unknown
    values fall back to :data:`DEFAULT_RESPONSE_FORMAT`.
    """
    fmt = response_format if response_format in RESPONSE_FORMATS else DEFAULT_RESPONSE_FORMAT
    payload = {
        "type": "event",
        "eventName": "askai_response",
        "data": {"format": fmt, "responseType": fmt},
    }
    return _sse(payload)


def content_event(content: str) -> str:
    """Build a streamed content chunk event."""
    return _sse({"type": "content", "content": content})


def error_event(message: str) -> str:
    """Build an error event."""
    return _sse({"type": "error", "error": message})


def done_event() -> str:
    """Terminal SSE marker."""
    return "data: [DONE]\n\n"
