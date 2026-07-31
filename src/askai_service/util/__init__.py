"""Shared Ask AI helpers used by both the mounted and standalone service.

Modules:
    llm_config  — resolve LiteLLM proxy url/api_key/model from tenant config + env
    em_headers  — build Enterprise Memory request headers (auth + tracing)
    sse_events  — Server-Sent Event builders (source, response-format, content)
"""
