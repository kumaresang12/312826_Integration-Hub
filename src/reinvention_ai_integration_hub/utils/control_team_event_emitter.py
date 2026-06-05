from __future__ import annotations

import asyncio
import logging
import os
import sys
import threading
import uuid
from collections.abc import Mapping
from contextvars import ContextVar, Token as ContextToken
from pathlib import Path
from typing import TYPE_CHECKING, Any

try:
    from event_library import EventContext, send_event
except ModuleNotFoundError:
    # Support local workspace layout where event-library is vendored in-repo.
    _event_library_src = Path(__file__).resolve().parents[3] / "event-library" / "src"
    if _event_library_src.exists() and str(_event_library_src) not in sys.path:
        sys.path.insert(0, str(_event_library_src))
    from event_library import EventContext, send_event

if TYPE_CHECKING:
    from fastapi import Request

logger = logging.getLogger(__name__)

# Ensure both import paths resolve to the same module instance so ContextVar/cache
# state is shared across auth dependency and event producers.
if __name__ == "utils.control_team_event_emitter":
    sys.modules.setdefault(
        "reinvention_ai_integration_hub.utils.control_team_event_emitter",
        sys.modules[__name__],
    )
elif __name__ == "reinvention_ai_integration_hub.utils.control_team_event_emitter":
    sys.modules.setdefault("utils.control_team_event_emitter", sys.modules[__name__])

_EVENT_JWT_TOKEN: ContextVar[str | None] = ContextVar("event_jwt_token", default=None)
_EVENT_TRACE_ID: ContextVar[str | None] = ContextVar("event_trace_id", default=None)
_EVENT_SESSION_ID: ContextVar[str | None] = ContextVar("event_session_id", default=None)
_EVENT_CHAT_ID: ContextVar[str | None] = ContextVar("event_chat_id", default=None)

_JWT_CACHE_LOCK = threading.Lock()
_JWT_BY_TRACE: dict[str, str] = {}
_JWT_BY_SESSION: dict[str, str] = {}
_JWT_BY_CHAT: dict[str, str] = {}
_DEFAULT_EVENT_JWT: str | None = None

_HUB_STREAM_STARTED = "hub.stream.started"
_HUB_STREAM_COMPLETED = "hub.stream.completed"
_HUB_STREAM_FAILED = "hub.stream.failed"
_STREAM_STARTED_DESCRIPTION = "Stream started"
_STREAM_COMPLETED_DESCRIPTION = "Stream ended"
_STREAM_FAILED_DESCRIPTION = "Stream failed"

_SUPPORTED_EVENTS = {
    "stream_lifecycle",
    "journey_lifecycle",
    "step_lifecycle",
    "auth_lifecycle",
    "access_lifecycle",
    "validation_lifecycle",
    "resource_lifecycle",
    "state_lifecycle",
    "dependency_lifecycle",
    "timeout_lifecycle",
    "internal_lifecycle",
}

_EVENT_TYPE_MAP: dict[tuple[str, str], str] = {
    ("stream_lifecycle", "started"): _HUB_STREAM_STARTED,
    ("stream_lifecycle", "completed"): _HUB_STREAM_COMPLETED,
    ("stream_lifecycle", "failed"): _HUB_STREAM_FAILED,
    ("journey_lifecycle", "journey_run_started"): "hub.journey.execution.started",
    ("journey_lifecycle", "journey_run_completed"): "hub.journey.execution.completed",
    ("journey_lifecycle", "journey_run_failed"): "hub.journey.execution.failed",
    ("step_lifecycle", "started"): "hub.step.execution.started",
    ("step_lifecycle", "completed"): "hub.step.execution.completed",
    ("step_lifecycle", "failed"): "hub.step.execution.failed",
    ("step_lifecycle", "retry"): "hub.step.execution.retry",
    ("auth_lifecycle", "failed"): "hub.auth.failed",
    ("access_lifecycle", "denied"): "hub.access.denied",
    ("validation_lifecycle", "failed"): "hub.validation.failed",
    ("resource_lifecycle", "not_found"): "hub.resource.not_found",
    ("state_lifecycle", "conflict"): "hub.state.conflict",
    ("dependency_lifecycle", "unavailable"): "hub.dependency.unavailable",
    ("timeout_lifecycle", "failed"): "hub.timeout",
    ("internal_lifecycle", "failed"): "hub.internal.error",
}

_DESCRIPTION_MAP: dict[tuple[str, str], str] = {
    ("stream_lifecycle", "started"): _STREAM_STARTED_DESCRIPTION,
    ("stream_lifecycle", "completed"): _STREAM_COMPLETED_DESCRIPTION,
    ("stream_lifecycle", "failed"): _STREAM_FAILED_DESCRIPTION,
    ("journey_lifecycle", "journey_run_started"): "Journey execution started",
    ("journey_lifecycle", "journey_run_completed"): "Journey execution completed",
    ("journey_lifecycle", "journey_run_failed"): "Journey execution failed",
    ("step_lifecycle", "started"): "Step execution started",
    ("step_lifecycle", "completed"): "Step execution completed",
    ("step_lifecycle", "failed"): "Step execution failed",
    ("step_lifecycle", "retry"): "Step retry started",
    ("auth_lifecycle", "failed"): "Authentication failed",
    ("access_lifecycle", "denied"): "Access denied",
    ("validation_lifecycle", "failed"): "Validation failed",
    ("resource_lifecycle", "not_found"): "Resource not found",
    ("state_lifecycle", "conflict"): "State conflict",
    ("dependency_lifecycle", "unavailable"): "Dependency unavailable",
    ("timeout_lifecycle", "failed"): "Operation timed out",
    ("internal_lifecycle", "failed"): "Internal error",
}

_SEVERITY_MAP: dict[tuple[str, str], str] = {
    ("stream_lifecycle", "started"): "info",
    ("stream_lifecycle", "completed"): "info",
    ("stream_lifecycle", "failed"): "error",
    ("journey_lifecycle", "journey_run_started"): "info",
    ("journey_lifecycle", "journey_run_completed"): "info",
    ("journey_lifecycle", "journey_run_failed"): "error",
    ("step_lifecycle", "started"): "info",
    ("step_lifecycle", "completed"): "info",
    ("step_lifecycle", "failed"): "error",
    ("step_lifecycle", "retry"): "warning",
    ("auth_lifecycle", "failed"): "error",
    ("access_lifecycle", "denied"): "error",
    ("validation_lifecycle", "failed"): "error",
    ("resource_lifecycle", "not_found"): "error",
    ("state_lifecycle", "conflict"): "error",
    ("dependency_lifecycle", "unavailable"): "error",
    ("timeout_lifecycle", "failed"): "error",
    ("internal_lifecycle", "failed"): "error",
}

_STATUS_MAP: dict[str, str] = {
    "started": "started",
    "completed": "completed",
    "failed": "failed",
    "denied": "failed",
    "not_found": "failed",
    "conflict": "failed",
    "unavailable": "failed",
    "retry": "in_progress",
    "journey_run_started": "started",
    "journey_run_completed": "completed",
    "journey_run_failed": "failed",
}

_AUTH_FIELD_KEYS = ("authorization", "access_token", "bearer_token", "token", "jwt", "jwt_token")
_BEARER_PREFIX = "bearer "
_CT_EVENTS_ENABLED_ENV = "CT_EVENTS_ENABLED"
_NEW_ERROR_EVENT_NAMES = {
    "auth_lifecycle",
    "access_lifecycle",
    "validation_lifecycle",
    "resource_lifecycle",
    "state_lifecycle",
    "dependency_lifecycle",
    "timeout_lifecycle",
    "internal_lifecycle",
}

def _normalize_trace_id(trace_id: str | None) -> str | None:
    if not isinstance(trace_id, str):
        return None
    candidate = trace_id.strip()
    if not candidate:
        return None
    return candidate


def _resolve_trace_id(*candidates: str | None) -> str:
    for candidate in candidates:
        normalized = _normalize_trace_id(candidate)
        if normalized:
            return normalized
    return str(uuid.uuid4())


def _ct_events_enabled() -> bool:
    raw_value = os.getenv(_CT_EVENTS_ENABLED_ENV)
    if raw_value is None:
        return True
    return raw_value.strip().lower() == "true"


def _iter_mapping_with_metadata(source: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    if not isinstance(source, Mapping):
        return []
    metadata = source.get("metadata")
    if isinstance(metadata, Mapping):
        return [source, metadata]
    return [source]


def _extract_bearer_token_from_sources(sources: list[Mapping[str, Any]]) -> str | None:
    for source in sources:
        auth = source.get("authorization")
        if isinstance(auth, str) and auth.strip():
            auth = auth.strip()
            if auth.lower().startswith(_BEARER_PREFIX):
                return auth.split(" ", 1)[1].strip() or None
            return auth
        for key in _AUTH_FIELD_KEYS[1:]:
            value = source.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None

def extract_trace_id(request: Request) -> str:
    return _resolve_trace_id(
        request.headers.get("trace_id"),
        request.headers.get("trace-id"),
        request.headers.get("x-trace-id"),
    )

def extract_bearer_token(request: Request) -> str | None:
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith(_BEARER_PREFIX):
        return auth_header.split(" ", 1)[1].strip() or None
    return None


def _extract_bearer_token_from_event(event: Mapping[str, Any]) -> str | None:
    data = event.get("data") if isinstance(event.get("data"), Mapping) else {}
    for parent_source in (event, data):
        token = _extract_bearer_token_from_sources(_iter_mapping_with_metadata(parent_source))
        if token:
            return token
    return None


def _extract_field_from_event(event: Mapping[str, Any], field_name: str) -> str | None:
    data = event.get("data") if isinstance(event.get("data"), Mapping) else {}
    for parent_source in (event, data):
        for source in _iter_mapping_with_metadata(parent_source):
            value = source.get(field_name)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _extract_session_id_from_event(event: Mapping[str, Any]) -> str | None:
    return _extract_field_from_event(event, "session_id")


def _extract_trace_id_from_event(event: Mapping[str, Any]) -> str | None:
    data = event.get("data") if isinstance(event.get("data"), Mapping) else {}
    for parent_source in (event, data):
        for source in _iter_mapping_with_metadata(parent_source):
            for key in ("trace_id",):
                value = source.get(key)
                normalized = _normalize_trace_id(value)
                if normalized:
                    return normalized
    return None


def _extract_session_id_from_payload(payload: Mapping[str, Any]) -> str | None:
    for source in _iter_mapping_with_metadata(payload):
        value = source.get("session_id")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _extract_field_from_payload(payload: Mapping[str, Any], field_name: str) -> str | None:
    for source in _iter_mapping_with_metadata(payload):
        value = source.get(field_name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _extract_trace_id_from_payload(payload: Mapping[str, Any]) -> str | None:
    for source in _iter_mapping_with_metadata(payload):
        for key in ("trace_id",):
            value = source.get(key)
            normalized = _normalize_trace_id(value)
            if normalized:
                return normalized
    return None


def _extract_bearer_token_from_payload(payload: Mapping[str, Any]) -> str | None:
    return _extract_bearer_token_from_sources(_iter_mapping_with_metadata(payload))


def _strip_auth_fields(payload: Mapping[str, Any]) -> dict[str, Any]:
    sanitized_payload = dict(payload)
    for key in _AUTH_FIELD_KEYS:
        sanitized_payload.pop(key, None)

    metadata = sanitized_payload.get("metadata")
    if isinstance(metadata, Mapping):
        sanitized_metadata = dict(metadata)
        for key in _AUTH_FIELD_KEYS:
            sanitized_metadata.pop(key, None)
        sanitized_payload["metadata"] = sanitized_metadata

    return sanitized_payload


def _extract_logged_identifiers(payload: Mapping[str, Any] | None) -> tuple[str, str, str, str]:
    if not isinstance(payload, Mapping):
        return (
            get_event_session_id() or "",
            get_event_chat_id() or "",
            "",
            "",
        )
    session_id = _extract_session_id_from_payload(payload) or get_event_session_id() or ""
    chat_id = _extract_field_from_payload(payload, "chat_id") or get_event_chat_id() or ""
    workflow_id = _extract_field_from_payload(payload, "workflow_id") or ""
    journey_id = _extract_field_from_payload(payload, "journey_id") or ""
    return (session_id, chat_id, workflow_id, journey_id)


def _remember_jwt_for_stream(
    jwt_token: str | None,
    trace_id: str | None,
    session_id: str | None,
    chat_id: str | None,
) -> None:
    normalized_jwt = jwt_token.strip() if isinstance(jwt_token, str) and jwt_token.strip() else None
    normalized_trace_id = _normalize_trace_id(trace_id)
    if not normalized_jwt:
        return
    with _JWT_CACHE_LOCK:
        global _DEFAULT_EVENT_JWT
        _DEFAULT_EVENT_JWT = normalized_jwt
        if normalized_trace_id:
            _JWT_BY_TRACE[normalized_trace_id] = normalized_jwt
        if isinstance(session_id, str) and session_id.strip():
            _JWT_BY_SESSION[session_id.strip()] = normalized_jwt
        if isinstance(chat_id, str) and chat_id.strip():
            _JWT_BY_CHAT[chat_id.strip()] = normalized_jwt


def _lookup_jwt_for_stream(trace_id: str | None, session_id: str | None, chat_id: str | None) -> str | None:
    with _JWT_CACHE_LOCK:
        normalized_trace_id = _normalize_trace_id(trace_id)
        if normalized_trace_id:
            jwt = _JWT_BY_TRACE.get(normalized_trace_id)
            if jwt:
                return jwt
        if isinstance(session_id, str) and session_id.strip():
            jwt = _JWT_BY_SESSION.get(session_id.strip())
            if jwt:
                return jwt
        if isinstance(chat_id, str) and chat_id.strip():
            jwt = _JWT_BY_CHAT.get(chat_id.strip())
            if jwt:
                return jwt
        if _DEFAULT_EVENT_JWT:
            return _DEFAULT_EVENT_JWT
    return None


def _build_base_logged_context(context: EventContext, session_id: str) -> dict[str, Any]:
    return {
        "trace_id": context.trace_id or "",
        "actor_type": context.actor_type or "",
        "jwt": context.jwt_token or get_event_jwt_token() or _lookup_jwt_for_stream(context.trace_id, session_id, get_event_chat_id()) or "",
        "status": context.status or "",
        "session_id": session_id,
    }


def _build_logged_context(
    event_type: str,
    context: EventContext,
    payload: Mapping[str, Any] | None,
) -> dict[str, Any]:
    session_id, chat_id, workflow_id, journey_id = _extract_logged_identifiers(payload)
    base_context = _build_base_logged_context(context, session_id)

    if not base_context["jwt"]:
        base_context["jwt"] = _lookup_jwt_for_stream(context.trace_id, session_id, chat_id) or ""

    if event_type == _HUB_STREAM_STARTED:
        base_context["chat_id"] = chat_id
        return base_context

    if event_type.startswith("hub.journey.execution"):
        if workflow_id:
            base_context["workflow_id"] = workflow_id
        if journey_id:
            base_context["journey_id"] = journey_id

    return base_context


def _sanitize_stream_started_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        return {
            "description": _STREAM_STARTED_DESCRIPTION,
            "severity": "info",
        }
    return _compact({
        "description": payload.get("description") or _STREAM_STARTED_DESCRIPTION,
        "severity": payload.get("severity") or "info",
        "model": _extract_field_from_payload(payload, "model"),
        "timestamp": payload.get("timestamp"),
    })


def _sanitize_stream_completed_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        return {
            "description": _STREAM_COMPLETED_DESCRIPTION,
            "severity": "info",
        }
    latency_ms = payload.get("latency_ms")
    if latency_ms is None:
        latency_ms = payload.get("total_time_ms")
    return _compact({
        "description": payload.get("description") or _STREAM_COMPLETED_DESCRIPTION,
        "severity": payload.get("severity") or "info",
        "model": _extract_field_from_payload(payload, "model"),
        "timestamp": payload.get("timestamp"),
        "is_task_complete": payload.get("is_task_complete"),
        "task_name": _extract_field_from_payload(payload, "task_name"),
        "task_response": _extract_field_from_payload(payload, "task_response"),
        "latency_ms": latency_ms,
        "total_characters": payload.get("total_characters"),
        "total_chunks": payload.get("total_chunks"),
    })


def _sanitize_stream_failed_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        return {
            "description": _STREAM_FAILED_DESCRIPTION,
            "severity": "error",
        }
    latency_ms = payload.get("latency_ms")
    if latency_ms is None:
        latency_ms = payload.get("total_time_ms")
    error_message = (
        payload.get("error")
        or _extract_field_from_payload(payload, "error")
        or _extract_field_from_payload(payload, "task_response")
        or payload.get("message")
    )
    return _compact(
        {
            "description": payload.get("description") or _STREAM_FAILED_DESCRIPTION,
            "severity": payload.get("severity") or "error",
            "model": _extract_field_from_payload(payload, "model"),
            "error": error_message,
            "latency_ms": latency_ms,
            "timestamp": payload.get("timestamp"),
        }
    )


def _sanitize_journey_failed_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        return {
            "description": "Journey execution failed",
            "severity": "error",
        }
    return _compact(
        {
            "description": payload.get("description") or "Journey execution failed",
            "severity": payload.get("severity") or "error",
            "journey_id": _extract_field_from_payload(payload, "journey_id"),
            "steps_completed": payload.get("steps_completed"),
            "steps_failed": payload.get("steps_failed"),
            "steps_skipped": payload.get("steps_skipped"),
            "total_steps": payload.get("total_steps"),
            "error": payload.get("error") or payload.get("message"),
        }
    )


def _extract_step_mapping(payload: Mapping[str, Any], key: str) -> Any:
    if not isinstance(payload, Mapping):
        return None
    value = payload.get(key)
    if value is not None:
        return value
    step_data = payload.get("step")
    if isinstance(step_data, Mapping):
        step_value = step_data.get(key)
        if step_value is not None:
            return step_value
    result_data = payload.get("result")
    if isinstance(result_data, Mapping):
        result_value = result_data.get(key)
        if result_value is not None:
            return result_value
    return None


def _extract_step_completed_model(payload: Mapping[str, Any]) -> str | None:
    result_data = payload.get("result") if isinstance(payload, Mapping) else None
    if isinstance(result_data, Mapping):
        result_metadata = result_data.get("metadata")
        if isinstance(result_metadata, Mapping):
            metadata_model = result_metadata.get("model")
            if isinstance(metadata_model, str) and metadata_model.strip():
                return metadata_model.strip()

    model = _extract_step_mapping(payload, "model")
    if isinstance(model, str) and model.strip():
        return model.strip()
    return None


def _sanitize_step_started_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), Mapping) else {}
    return {
        "description": payload.get("description") or "Step execution started",
        "severity": payload.get("severity") or "info",
        "eventMessage": payload.get("eventMessage") or payload.get("event_message") or "Step started",
        "step_id": _extract_step_mapping(payload, "step_id"),
        "step_number": _extract_step_mapping(payload, "step_number"),
        "agent_used": _extract_step_mapping(payload, "agent_used") or _extract_step_mapping(payload, "agent_id"),
        "step_name": _extract_step_mapping(payload, "step_name") or _extract_step_mapping(payload, "name"),
        "agent_id": _extract_step_mapping(payload, "agent_id") or _extract_step_mapping(payload, "matched_agent_id"),
        "matched_agent_name": _extract_step_mapping(payload, "matched_agent_name"),
        "mcp_tool_name": _extract_step_mapping(payload, "mcp_tool_name"),
        "tool_chain": _extract_step_mapping(payload, "tool_chain"),
        "timestamp": payload.get("timestamp") or metadata.get("timestamp"),
    }


def _sanitize_step_completed_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    output_length = _extract_step_mapping(payload, "output_length")
    if output_length is None:
        output = _extract_step_mapping(payload, "output")
        if isinstance(output, str):
            output_length = len(output)
    step_description = None
    step_data = payload.get("step")
    if isinstance(step_data, Mapping):
        step_description = step_data.get("step_description") or step_data.get("description")
    if step_description is None:
        step_description = payload.get("step_description")
    if step_description is None:
        result_data = payload.get("result")
        if isinstance(result_data, Mapping):
            step_description = result_data.get("step_description") or result_data.get("description")
    duration_ms = _extract_step_mapping(payload, "duration_ms")
    latency_ms = duration_ms if duration_ms is not None else _extract_step_mapping(payload, "latency_ms")
    model = _extract_step_completed_model(payload)
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), Mapping) else {}
    return {
        "description": payload.get("description") or "Step execution completed",
        "severity": payload.get("severity") or "info",
        "eventMessage": payload.get("eventMessage") or payload.get("event_message") or "Step completed",
        "step_number": _extract_step_mapping(payload, "step_number"),
        "step_name": _extract_step_mapping(payload, "step_name") or _extract_step_mapping(payload, "name"),
        "step_description": step_description,
        "agent_id": _extract_step_mapping(payload, "agent_id") or _extract_step_mapping(payload, "matched_agent_id"),
        "output_length": output_length,
        "error": _extract_step_mapping(payload, "error"),
        "duration_ms": duration_ms,
        "latency_ms": latency_ms,
        "timestamp": payload.get("timestamp") or metadata.get("timestamp"),
        "mcp_tool_name": _extract_step_mapping(payload, "mcp_tool_name"),
        "tool_chain": _extract_step_mapping(payload, "tool_chain"),
        "model": model,
    }


def _sanitize_step_failed_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    return _compact(
        {
            "description": payload.get("description") or "Step execution failed",
            "severity": payload.get("severity") or "error",
            "step_id": _extract_step_mapping(payload, "step_id"),
            "step_number": _extract_step_mapping(payload, "step_number"),
            "step_name": _extract_step_mapping(payload, "step_name") or _extract_step_mapping(payload, "name"),
            "agent_id": _extract_step_mapping(payload, "agent_id") or _extract_step_mapping(payload, "matched_agent_id"),
            "error": _extract_step_mapping(payload, "error") or payload.get("error") or payload.get("message"),
            "duration_ms": _extract_step_mapping(payload, "duration_ms"),
        }
    )


def _parse_latency_ms(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        return int(value) if value >= 0 else None
    if isinstance(value, str):
        candidate = value.strip()
        if candidate.isdigit():
            return int(candidate)
    return None


def _promote_context_fields(payload: Mapping[str, Any] | None) -> tuple[dict[str, Any], str | None, int | None]:
    if not isinstance(payload, Mapping):
        return {}, None, None

    prepared_payload = dict(payload)
    workflow_id = _extract_field_from_payload(payload, "workflow_id")
    latency_ms = _parse_latency_ms(prepared_payload.get("latency_ms"))
    if latency_ms is None:
        latency_ms = _parse_latency_ms(prepared_payload.get("duration_ms"))

    prepared_payload.pop("workflow_id", None)
    prepared_payload.pop("latency_ms", None)
    prepared_payload.pop("duration_ms", None)
    prepared_payload.pop("status", None)

    metadata = prepared_payload.get("metadata")
    if isinstance(metadata, Mapping):
        sanitized_metadata = dict(metadata)
        sanitized_metadata.pop("workflow_id", None)
        sanitized_metadata.pop("latency_ms", None)
        sanitized_metadata.pop("duration_ms", None)
        sanitized_metadata.pop("status", None)
        prepared_payload["metadata"] = sanitized_metadata

    return prepared_payload, workflow_id, latency_ms


def set_event_jwt_token(jwt_token: str | None) -> ContextToken:
    normalized_jwt = jwt_token.strip() if isinstance(jwt_token, str) and jwt_token.strip() else None
    _remember_jwt_for_stream(normalized_jwt, get_event_trace_id(), get_event_session_id(), get_event_chat_id())
    return _EVENT_JWT_TOKEN.set(normalized_jwt)


def reset_event_jwt_token(token: ContextToken) -> None:
    _EVENT_JWT_TOKEN.reset(token)


def get_event_jwt_token() -> str | None:
    return _EVENT_JWT_TOKEN.get()


def set_event_session_id(session_id: str | None) -> ContextToken:
    return _EVENT_SESSION_ID.set(session_id)


def reset_event_session_id(token: ContextToken) -> None:
    _EVENT_SESSION_ID.reset(token)


def get_event_session_id() -> str | None:
    return _EVENT_SESSION_ID.get()


def set_event_chat_id(chat_id: str | None) -> ContextToken:
    return _EVENT_CHAT_ID.set(chat_id)


def reset_event_chat_id(token: ContextToken) -> None:
    _EVENT_CHAT_ID.reset(token)


def get_event_chat_id() -> str | None:
    return _EVENT_CHAT_ID.get()


def set_event_trace_id(trace_id: str | None) -> ContextToken:
    return _EVENT_TRACE_ID.set(_normalize_trace_id(trace_id))


def reset_event_trace_id(token: ContextToken) -> None:
    _EVENT_TRACE_ID.reset(token)


def get_event_trace_id() -> str | None:
    return _EVENT_TRACE_ID.get()


def remember_event_jwt_context(
    *,
    jwt_token: str | None,
    trace_id: str | None = None,
    session_id: str | None = None,
    chat_id: str | None = None,
) -> None:
    """Seed JWT fallback caches for downstream async/event bridge paths."""
    _remember_jwt_for_stream(jwt_token, trace_id, session_id, chat_id)


def _compact(data: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in data.items() if v is not None}


def _is_failed_flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value is False
    if isinstance(value, str):
        return value.strip().lower() in {"failed", "error", "false", "0"}
    return False


def _resolve_event_key(event_name: str, event_status: str, event: Mapping[str, Any]) -> tuple[str, str]:
    """Resolve event key, deriving failed stream/journey variants from payload state."""
    status = event_status.lower()
    data = event.get("data") if isinstance(event.get("data"), Mapping) else {}

    if event_name == "journey_lifecycle" and status == "journey_run_completed":
        run_status = data.get("status")
        if isinstance(run_status, str) and run_status.strip().lower() == "failed":
            return (event_name, "journey_run_failed")

    if event_name == "stream_lifecycle" and status == "completed":
        is_task_complete = data.get("is_task_complete") if isinstance(data, Mapping) else None
        if is_task_complete is None:
            is_task_complete = event.get("is_task_complete")
        if _is_failed_flag(is_task_complete):
            return (event_name, "failed")

    return (event_name, status)


def _canonical_status(event_name: str, status: str) -> str:
    if event_name == "journey_lifecycle":
        return {
            "journey_run_started": "started",
            "journey_run_completed": "completed",
            "journey_run_failed": "failed",
        }.get(status.lower(), status.lower())
    return status.lower()


def _get_kafka_event_type(event_name: str, event_status: str) -> str:
    key = (event_name, event_status.lower())
    if key in _EVENT_TYPE_MAP:
        return _EVENT_TYPE_MAP[key]
    canonical = _canonical_status(event_name, event_status)
    return _EVENT_TYPE_MAP.get((event_name, canonical), f"hub.{event_name}.{canonical}")


def _build_event_payload(*, description: str, severity: str, **fields: Any) -> dict[str, Any]:
    return _compact({"description": description, "severity": severity, **fields})


def _build_error_event(
    *,
    event_name: str,
    event_status: str,
    error_name: str,
    error_message: str,
    trace_id: str | None = None,
    details: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    event_key = (event_name, event_status.lower())
    event_message = _DESCRIPTION_MAP.get(event_key, f"{event_name}:{event_status}")
    detail_fields = dict(details or {})
    payload = _compact(
        {
            "error": error_name,
            "error_message": error_message,
            **detail_fields,
        }
    )
    return {
        "type": "event",
        "eventName": event_name,
        "eventStatus": event_status,
        "eventMessage": event_message,
        "trace_id": trace_id,
        "data": payload,
    }


def emit_http_error_event(
    *,
    status_code: int,
    error_name: str,
    error_message: str,
    trace_id: str | None = None,
    endpoint: str | None = None,
    method: str | None = None,
    **extra_fields: Any,
) -> None:
    """Emit a specific hub error event derived from HTTP status code."""
    if status_code == 401:
        event_name, event_status = "auth_lifecycle", "failed"
    elif status_code == 403:
        event_name, event_status = "access_lifecycle", "denied"
    elif status_code == 400:
        event_name, event_status = "validation_lifecycle", "failed"
    elif status_code == 404:
        event_name, event_status = "resource_lifecycle", "not_found"
    elif status_code == 409:
        event_name, event_status = "state_lifecycle", "conflict"
    elif status_code == 503:
        event_name, event_status = "dependency_lifecycle", "unavailable"
    elif status_code in (408, 504):
        event_name, event_status = "timeout_lifecycle", "failed"
    else:
        event_name, event_status = "internal_lifecycle", "failed"

    emit_control_team_event(
        _build_error_event(
            event_name=event_name,
            event_status=event_status,
            error_name=error_name,
            error_message=error_message,
            trace_id=trace_id,
            details={
                "http_status": status_code,
                "endpoint": endpoint,
                "method": method,
                **extra_fields,
            },
        )
    )


def emit_internal_error_event(
    *,
    error_name: str,
    error_message: str,
    trace_id: str | None = None,
    endpoint: str | None = None,
    method: str | None = None,
    **extra_fields: Any,
) -> None:
    emit_control_team_event(
        _build_error_event(
            event_name="internal_lifecycle",
            event_status="failed",
            error_name=error_name,
            error_message=error_message,
            trace_id=trace_id,
            details={
                "http_status": 500,
                "endpoint": endpoint,
                "method": method,
                **extra_fields,
            },
        )
    )


def build_event_context(
    *,
    trace_id: str | None = None,
    actor_type: str = "system",
    status: str = "success",
    jwt_token: str | None = None,
    workflow_id: str | None = None,
    latency_ms: int | None = None,
    schema_version: str = "v1.0.0",
) -> EventContext:
    if jwt_token is None:
        jwt_token = _EVENT_JWT_TOKEN.get() or _lookup_jwt_for_stream(trace_id, get_event_session_id(), get_event_chat_id())
    if trace_id is None:
        trace_id = _EVENT_TRACE_ID.get()
    trace_id = _resolve_trace_id(trace_id)
    return EventContext(
        schema_version=schema_version,
        trace_id=trace_id,
        actor_type=actor_type,
        status=status,
        workflow_id=workflow_id,
        latency_ms=latency_ms,
        source="integration-hub",
        jwt_token=jwt_token,
    )


async def emit_event(
    *,
    event_type: str,
    context: EventContext,
    payload: dict[str, Any],
) -> None:
    if not _ct_events_enabled():
        return

    try:
        logger.info(
            "[HUB_EVENT_BRIDGE] event_type : %s is emmitted ",  
            event_type
        )
        await send_event(
            event_type=event_type,
            context=context,
            payload=payload,
        )
        logger.info(
            "[HUB_EVENT] emitted event_type=%s trace_id=%s status=%s",
            event_type,
            context.trace_id,
            context.status,
        )
    except Exception as e:
        logger.warning("Failed to emit event '%s': %s", event_type, e, exc_info=True)


async def _emit_hub_lifecycle_event(
    *,
    event_type: str,
    status: str,
    actor_type: str,
    payload: dict[str, Any],
) -> None:
    if not _ct_events_enabled():
        return

    session_id = _extract_session_id_from_payload(payload) or get_event_session_id()
    chat_id = _extract_field_from_payload(payload, "chat_id") or get_event_chat_id()
    trace_id = _resolve_trace_id(_EVENT_TRACE_ID.get(), _extract_trace_id_from_payload(payload))
    jwt_token = (
        _EVENT_JWT_TOKEN.get()
        or _extract_bearer_token_from_payload(payload)
        or _lookup_jwt_for_stream(trace_id, session_id, chat_id)
    )

    _remember_jwt_for_stream(jwt_token, trace_id, session_id, chat_id)

    set_event_trace_id(trace_id)
    set_event_jwt_token(jwt_token)
    set_event_session_id(session_id)
    set_event_chat_id(chat_id)

    payload = _strip_auth_fields(payload)
    if event_type == _HUB_STREAM_STARTED:
        payload = _sanitize_stream_started_payload(payload)
    elif event_type == _HUB_STREAM_COMPLETED:
        payload = _sanitize_stream_completed_payload(payload)

    payload, workflow_id, latency_ms = _promote_context_fields(payload)

    await emit_event(
        event_type=event_type,
        context=build_event_context(
            trace_id=trace_id,
            actor_type=actor_type,
            status=status,
            jwt_token=jwt_token,
            workflow_id=workflow_id,
            latency_ms=latency_ms,
        ),
        payload=payload,
    )


async def emit_stream_started_event(
    *,
    model: str | None = None,
    timestamp: str | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type=_HUB_STREAM_STARTED,
        status="started",
        actor_type="system",
        payload=_build_event_payload(
            description=_STREAM_STARTED_DESCRIPTION,
            severity="info",
            status="started",
            model=model,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_stream_completed_event(
    *,
    model: str | None = None,
    total_time_ms: int | None = None,
    task_name: str | None = None,
    task_response: str | None = None,
    is_task_complete: bool = True,
    total_chunks: int | None = None,
    total_characters: int | None = None,
    timestamp: str | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type=_HUB_STREAM_COMPLETED,
        status="completed",
        actor_type="system",
        payload=_build_event_payload(
            description=_STREAM_COMPLETED_DESCRIPTION,
            severity="info",
            status="completed",
            model=model,
            total_time_ms=total_time_ms,
            task_name=task_name,
            task_response=task_response,
            is_task_complete=is_task_complete,
            total_chunks=total_chunks,
            total_characters=total_characters,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_journey_execution_started_event(
    *,
    total_steps: int | None = None,
    event_message: str | None = None,
    timestamp: str | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.journey.execution.started",
        status="started",
        actor_type="system",
        payload=_build_event_payload(
            description="Journey execution started",
            severity="info",
            status="started",
            total_steps=total_steps,
            event_message=event_message or f"Starting execution of {total_steps or 0} steps (max 1 concurrent)",
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_journey_execution_completed_event(
    *,
    journey_id: str | None = None,
    steps_completed: int | None = None,
    steps_failed: int | None = None,
    steps_skipped: int | None = None,
    total_steps: int | None = None,
    event_message: str | None = None,
    timestamp: str | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.journey.execution.completed",
        status="completed",
        actor_type="system",
        payload=_build_event_payload(
            description="Journey execution completed",
            severity="info",
            status="completed",
            journey_id=journey_id,
            steps_completed=steps_completed,
            steps_failed=steps_failed,
            steps_skipped=steps_skipped,
            total_steps=total_steps,
            event_message=event_message or "Execution completed successfully",
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_step_execution_started_event(
    *,
    step_id: str | None = None,
    step_number: int | None = None,
    step_name: str | None = None,
    agent_id: str | None = None,
    agent_used: str | None = None,
    matched_agent_name: str | None = None,
    mcp_tool_name: str | None = None,
    tool_chain: list | None = None,
    event_message: str | None = None,
    timestamp: float | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.step.execution.started",
        status="started",
        actor_type="agent",
        payload=_build_event_payload(
            description="Step execution started",
            severity="info",
            eventMessage=event_message or f"Step {step_number}: started",
            step_id=step_id,
            step_number=step_number,
            step_name=step_name,
            agent_id=agent_id,
            agent_used=agent_used,
            matched_agent_name=matched_agent_name,
            mcp_tool_name=mcp_tool_name,
            tool_chain=tool_chain,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_step_execution_completed_event(
    *,
    step_number: int | None = None,
    step_name: str | None = None,
    step_description: str | None = None,
    agent_id: str | None = None,
    output_length: int | None = None,
    error: str | None = None,
    duration_ms: int | None = None,
    mcp_tool_name: str | None = None,
    tool_chain: list | None = None,
    model: str | None = None,
    event_message: str | None = None,
    timestamp: float | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.step.execution.completed",
        status="completed",
        actor_type="agent",
        payload=_build_event_payload(
            description="Step execution completed",
            severity="info",
            eventMessage=event_message or f"Step {step_number}: completed",
            step_number=step_number,
            step_name=step_name,
            step_description=step_description,
            agent_id=agent_id,
            output_length=output_length,
            error=error,
            duration_ms=duration_ms,
            mcp_tool_name=mcp_tool_name,
            tool_chain=tool_chain,
            model=model,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_step_execution_failed_event(
    *,
    step_number: int | None = None,
    step_name: str | None = None,
    agent_id: str | None = None,
    mcp_tool_name: str | None = None,
    error: str | None = None,
    duration_ms: int | None = None,
    event_message: str | None = None,
    timestamp: float | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.step.execution.failed",
        status="failed",
        actor_type="agent",
        payload=_build_event_payload(
            description="Step execution failed",
            severity="error",
            eventMessage=event_message or f"Step {step_number}: failed",
            step_number=step_number,
            step_name=step_name,
            agent_id=agent_id,
            mcp_tool_name=mcp_tool_name,
            error=error,
            duration_ms=duration_ms,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


async def emit_step_execution_retry_event(
    *,
    step_number: int | None = None,
    step_name: str | None = None,
    agent_id: str | None = None,
    retry_attempt: int | None = None,
    retry_reason: str | None = None,
    event_message: str | None = None,
    timestamp: float | None = None,
    **extra_fields: Any,
) -> None:
    await _emit_hub_lifecycle_event(
        event_type="hub.step.execution.retry",
        status="in_progress",
        actor_type="agent",
        payload=_build_event_payload(
            description="Step retry started",
            severity="warning",
            eventMessage=event_message or f"Step retry triggered: {step_name}",
            step_number=step_number,
            step_name=step_name,
            agent_id=agent_id,
            retry_attempt=retry_attempt,
            retry_reason=retry_reason,
            timestamp=timestamp,
            **extra_fields,
        ),
    )


def _build_context_from_canvas_event(
    event: Mapping[str, Any],
    *,
    resolved_status: str | None = None,
    resolved_event_name: str | None = None,
) -> EventContext:
    event_name = str(event.get("eventName", ""))
    event_status = str(event.get("eventStatus") or event.get("status") or "")
    event_trace_id = _extract_trace_id_from_event(event)
    event_session_id = _extract_session_id_from_event(event)
    event_chat_id = _extract_field_from_event(event, "chat_id")
    trace_id = _resolve_trace_id(event_trace_id, _EVENT_TRACE_ID.get())
    jwt = (
        _extract_bearer_token_from_event(event)
        or _EVENT_JWT_TOKEN.get()
        or _lookup_jwt_for_stream(trace_id, event_session_id, event_chat_id)
    )
    status_key = (resolved_status or event_status).lower()
    resolved_name = resolved_event_name or event_name
    workflow_id = None
    canonical_status = _STATUS_MAP.get(status_key, status_key)
    if resolved_name in {"stream_lifecycle", "journey_lifecycle"} and canonical_status == "failed":
        workflow_id = _extract_field_from_event(event, "workflow_id")
    return EventContext(
        schema_version="v1.0.0",
        trace_id=trace_id,
        actor_type="agent" if event_name == "step_lifecycle" else "system",
        status=_STATUS_MAP.get(status_key, "started"),
        workflow_id=workflow_id,
        source="integration-hub",
        jwt_token=jwt,
    )


def build_control_team_payload(event: Mapping[str, Any]) -> dict[str, Any] | None:
    event_name = str(event.get("eventName", ""))
    if event_name not in _SUPPORTED_EVENTS:
        return None
    event_status = str(event.get("eventStatus") or event.get("status") or "")
    key = _resolve_event_key(event_name, event_status, event)
    if key not in _EVENT_TYPE_MAP:
        return None
    payload: dict[str, Any] = {}
    if isinstance(event.get("data"), Mapping):
        payload.update(event["data"])
    for k, v in event.items():
        if k not in {"type", "eventName", "eventStatus", "eventMessage", "data", "trace_id"}:
            payload.setdefault(k, v)
    for identity_field in ("tenant_id", "user_id", "region", "session_id"):
        payload.pop(identity_field, None)
    resolved_status = key[1].lower()
    built_payload = _compact(_strip_auth_fields({
        "description": _DESCRIPTION_MAP.get(key, event_name),
        "severity": _SEVERITY_MAP.get(key, "info"),
        **payload,
    }))

    if event_name in _NEW_ERROR_EVENT_NAMES:
        built_payload.pop("status", None)
        built_payload.pop("trace_id", None)
        built_payload.pop("component", None)

    if key == ("stream_lifecycle", "failed"):
        return _sanitize_stream_failed_payload(built_payload)

    if key == ("journey_lifecycle", "journey_run_failed"):
        return _sanitize_journey_failed_payload(built_payload)

    if _EVENT_TYPE_MAP.get(key) == _HUB_STREAM_STARTED:
        return _sanitize_stream_started_payload(built_payload)

    if _EVENT_TYPE_MAP.get(key) == _HUB_STREAM_COMPLETED:
        return _sanitize_stream_completed_payload(built_payload)

    if event_name == "step_lifecycle" and event_status.lower() == "started":
        return _sanitize_step_started_payload(built_payload)

    if event_name == "step_lifecycle" and event_status.lower() == "completed":
        return _sanitize_step_completed_payload(built_payload)

    if event_name == "step_lifecycle" and event_status.lower() == "failed":
        return _sanitize_step_failed_payload(built_payload)

    return built_payload


async def _emit_from_canvas_event_async(event: Mapping[str, Any]) -> None:
    event_name = str(event.get("eventName", ""))
    event_status = str(event.get("eventStatus") or event.get("status") or "")
    resolved_key = _resolve_event_key(event_name, event_status, event)
    event_trace_id = _extract_trace_id_from_event(event)
    event_jwt = _extract_bearer_token_from_event(event)
    event_session_id = _extract_session_id_from_event(event)
    event_chat_id = _extract_field_from_event(event, "chat_id")

    _remember_jwt_for_stream(event_jwt, event_trace_id, event_session_id, event_chat_id)

    if event_trace_id:
        set_event_trace_id(event_trace_id)
    if event_jwt:
        set_event_jwt_token(event_jwt)
    if event_session_id:
        set_event_session_id(event_session_id)
    if event_chat_id:
        set_event_chat_id(event_chat_id)

    payload = build_control_team_payload(event)
    if payload is None:
        return
    payload, workflow_id, latency_ms = _promote_context_fields(payload)

    context = _build_context_from_canvas_event(
        event,
        resolved_status=resolved_key[1],
        resolved_event_name=resolved_key[0],
    )
    context = context.model_copy(
        update={
            "workflow_id": workflow_id or context.workflow_id,
            "latency_ms": latency_ms,
        }
    )
    set_event_trace_id(context.trace_id)

    try:
        mapped_event_type = _get_kafka_event_type(resolved_key[0], resolved_key[1])
        logger.debug(
            "Emitting event from canvas event: event_type=%s context=%s payload=%s",
            mapped_event_type,
            context,
            payload,
        )
        await emit_event(
            event_type=mapped_event_type,
            context=context,
            payload=payload,
        )
    except Exception as e:
        logger.warning("Failed to emit event '%s': %s", event_name, e, exc_info=True)


def emit_control_team_event(event: Mapping[str, Any]) -> None:
    if not _ct_events_enabled():
        return

    if str(event.get("eventName", "")) not in _SUPPORTED_EVENTS:
        return

    async def _emit() -> None:
        try:
            await _emit_from_canvas_event_async(event)
        except Exception:
            logger.exception("Failed to emit control-team event: %s", event.get("eventName", "unknown"))

    try:
        loop = asyncio.get_running_loop()
        task = loop.create_task(_emit())
        task.add_done_callback(lambda t: t.result() if not t.cancelled() else None)
    except RuntimeError:
        asyncio.run(_emit())
