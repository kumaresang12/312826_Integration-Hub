"""Validation rules for registry operations."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .stages import get_valid_stages

_REQUIRED_NON_EMPTY = "is required and must be a non-empty string"

_VALID_MCP_TRANSPORTS = frozenset({"http", "sse", "stdio"})
_VALID_MCP_AUTH_TYPES = frozenset({"none", "api_key", "bearer_token", "oauth2"})
_SEP986_NAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")


@dataclass(frozen=True)
class ValidationError:
    """Describes a single field-level validation failure."""

    field: str
    message: str


def _check_non_empty_string(
    payload: dict[str, object],
    field: str,
    errors: list[ValidationError],
) -> None:
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        errors.append(ValidationError(field, f"{field} {_REQUIRED_NON_EMPTY}"))


def validate_model_registration(payload: dict[str, object]) -> list[ValidationError]:
    """Validate a ``model_name`` + ``litellm_params.model`` registration payload."""
    errors: list[ValidationError] = []
    _check_non_empty_string(payload, "model_name", errors)
    litellm_params = payload.get("litellm_params")
    if not isinstance(litellm_params, dict):
        errors.append(
            ValidationError("litellm_params", "litellm_params is required and must be an object")
        )
    else:
        _check_non_empty_string(litellm_params, "model", errors)
    return errors


def validate_key_generation(payload: dict[str, object]) -> list[ValidationError]:
    """Validate an API key generation request (optional ``models`` list)."""
    errors: list[ValidationError] = []
    models = payload.get("models")
    if models is not None:
        if not isinstance(models, list) or not models:
            errors.append(
                ValidationError("models", "models must be a non-empty list when provided")
            )
        elif not all(isinstance(m, str) and m.strip() for m in models):
            errors.append(
                ValidationError("models", "each model in models must be a non-empty string")
            )
    return errors


def validate_team_creation(payload: dict[str, object]) -> list[ValidationError]:
    """Validate a team creation request (requires ``team_alias``)."""
    errors: list[ValidationError] = []
    _check_non_empty_string(payload, "team_alias", errors)
    return errors


def validate_agent_registration(payload: dict[str, object]) -> list[ValidationError]:
    """Validate an agent registration payload (name, card params, metadata, stages)."""
    errors: list[ValidationError] = []
    _check_non_empty_string(payload, "agent_name", errors)

    card_params = payload.get("agent_card_params")
    if card_params is not None:
        if not isinstance(card_params, dict):
            errors.append(
                ValidationError(
                    "agent_card_params", "agent_card_params must be an object when provided"
                )
            )
        else:
            desc = card_params.get("description")
            if desc is not None and (not isinstance(desc, str) or not desc.strip()):
                errors.append(
                    ValidationError(
                        "agent_card_params.description",
                        "description must be a non-empty string when provided",
                    )
                )

    metadata = payload.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            errors.append(ValidationError("metadata", "metadata must be an object when provided"))
        else:
            stages = metadata.get("stages")
            if stages is not None:
                if not isinstance(stages, list):
                    errors.append(
                        ValidationError("metadata.stages", "stages must be a list when provided")
                    )
                else:
                    valid_stages = get_valid_stages()
                    if not all(isinstance(s, str) and s in valid_stages for s in stages):
                        errors.append(
                            ValidationError(
                                "metadata.stages",
                                f"each stage must be one of {sorted(valid_stages)}",
                            )
                        )

            system = metadata.get("system")
            if system is not None and not isinstance(system, str):
                errors.append(
                    ValidationError("metadata.system", "system must be a string when provided")
                )

    return errors


def validate_mcp_server_registration(payload: dict[str, object]) -> list[ValidationError]:
    """Validate an MCP server registration (name, URL, transport, auth)."""
    errors: list[ValidationError] = []
    _check_non_empty_string(payload, "server_name", errors)
    server_name = payload.get("server_name")
    if (
        isinstance(server_name, str)
        and server_name.strip()
        and not _SEP986_NAME_RE.match(server_name.strip())
    ):
        errors.append(
            ValidationError(
                "server_name",
                "server_name must start with a letter and contain only "
                "letters, digits, hyphens, or underscores (SEP-986)",
            )
        )

    _check_non_empty_string(payload, "url", errors)

    transport = payload.get("transport")
    if not isinstance(transport, str) or transport not in _VALID_MCP_TRANSPORTS:
        errors.append(
            ValidationError(
                "transport",
                f"transport is required and must be one of {sorted(_VALID_MCP_TRANSPORTS)}",
            )
        )

    auth_type = payload.get("auth_type")
    if auth_type is not None:
        if not isinstance(auth_type, str) or auth_type not in _VALID_MCP_AUTH_TYPES:
            errors.append(
                ValidationError(
                    "auth_type",
                    f"auth_type must be one of {sorted(_VALID_MCP_AUTH_TYPES)} when provided",
                )
            )
        elif auth_type in ("api_key", "bearer_token"):
            auth_value = payload.get("auth_value")
            if not isinstance(auth_value, str) or not auth_value.strip():
                errors.append(
                    ValidationError(
                        "auth_value", f"auth_value is required when auth_type is '{auth_type}'"
                    )
                )

    return errors
