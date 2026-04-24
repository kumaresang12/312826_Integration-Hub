"""
HITL Detector
=============

Inspects tool schemas, tool descriptions, agent runtime config, and tool
outputs to determine whether Human-In-The-Loop intervention is required
before or after a tool executes.

Six HITL scenarios are handled:

1. LIST_SELECTION  — tool output is a list and the next tool in the chain
                     needs a single item selected from it.
2. MISSING_INPUT   — tool schema has required parameters that cannot be
                     inferred from step context or previous results.
3. FILE_UPLOAD     — tool schema contains a file/binary parameter.
4. CONVERSATIONAL  — tool description or schema indicates the tool is
                     interactive / conversational.
5. APPROVAL        — agent runtime config has hitl.requires_approval=true,
                     or tool description contains explicit approval keywords.
6. TOOL_FAILURE    — tool execution raised an exception; surface to human
                     to decide whether to retry, skip, or abort.
"""

import logging
import re
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# HITL scenario enum
# ---------------------------------------------------------------------------


class HITLScenario(str, Enum):
    LIST_SELECTION = "list_selection"  # Previous tool returned a list – pick one
    MISSING_INPUT = "missing_input"  # Required param cannot be auto-resolved
    FILE_UPLOAD = "file_upload"  # Tool expects a file upload
    CONVERSATIONAL = "conversational"  # Tool is interactive / conversational
    APPROVAL = "approval"  # Explicit human approval required
    TOOL_FAILURE = "tool_failure"  # Tool failed – human decides next action


# ---------------------------------------------------------------------------
# Keyword sets used for heuristic detection
# ---------------------------------------------------------------------------

# Approval heuristic: only fire when the description *explicitly* states the
# tool requires human sign-off as a workflow gate — not on incidental mentions
# of words like "approval" or "confirm" in a domain context.
# Phrases must appear as complete substrings (case-insensitive).
_APPROVAL_PHRASES: tuple[str, ...] = (
    "requires human approval",
    "requires approval",
    "requires human review",
    "requires manual review",
    "requires sign-off",
    "requires sign off",
    "awaits human approval",
    "awaits approval",
    "pending human approval",
    "pending approval",
    "human must approve",
    "manual approval required",
    "approval required",
    "review required before",
)

_CONVERSATIONAL_PHRASES: tuple[str, ...] = (
    "requires user input",
    "requires human input",
    "asks the user",
    "prompts the user",
    "waits for user response",
    "waits for input",
    "interactive session",
    "conversational interface",
    "multi-turn",
    "multi turn",
)

_FILE_PARAM_NAMES: set[str] = {
    "file",
    "upload",
    "attachment",
    "document",
    "image",
    "pdf",
    "csv",
    "spreadsheet",
    "binary",
    "blob",
    "file_path",
    "file_url",
    "file_content",
    "file_data",
}

_FILE_PARAM_TYPES: set[str] = {
    "binary",
    "file",
    "bytes",
    "base64",
}

# JSON Schema format values that indicate a file field
_FILE_SCHEMA_FORMATS: set[str] = {
    "binary",
    "byte",
    "base64",
}


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------


def _is_file_property(prop_name: str, prop_schema: dict) -> bool:
    """Return True if the property looks like a file/binary upload field."""
    # Scalar types can never be file uploads — skip all further checks.
    logger.info(f"Checking if property '{prop_name}' is a file upload field...")
    prop_type = str(prop_schema.get("type", "")).lower()
    if prop_type in {"boolean", "bool", "integer", "number"}:
        logger.info(
            f"Property '{prop_name}' is scalar type '{prop_type}', skipping file checks"
        )
        return False

    name_lower = prop_name.lower()
    if any(fp in name_lower for fp in _FILE_PARAM_NAMES):
        return True
    if prop_type in _FILE_PARAM_TYPES:
        return True
    prop_format = str(prop_schema.get("format", "")).lower()
    if prop_format in _FILE_SCHEMA_FORMATS:
        return True
    description = str(prop_schema.get("description", "")).lower()
    if any(fp in description for fp in {"upload", "file", "attachment", "binary"}):
        return True
    return False


def _schema_has_file_params(tool_schema: dict) -> list[str]:
    """Return names of file-type required parameters in the schema."""
    file_params: list[str] = []
    properties = tool_schema.get("properties", {})
    required = set(tool_schema.get("required", []))
    for prop_name, prop_schema in properties.items():
        if _is_file_property(prop_name, prop_schema):
            file_params.append(prop_name)
    return file_params


def _schema_missing_required_params(
    tool_schema: dict,
    resolved_args: dict,
) -> list[str]:
    """
    Return required parameter names that are absent from resolved_args
    and could not be auto-filled.  File params are excluded (handled by
    FILE_UPLOAD scenario instead).
    """
    required = tool_schema.get("required", [])
    properties = tool_schema.get("properties", {})
    missing: list[str] = []
    for param in required:
        if param in resolved_args:
            continue
        prop_schema = properties.get(param, {})
        if _is_file_property(param, prop_schema):
            continue
        missing.append(param)
    return missing


def _previous_output_is_list(previous_tool_result: Any) -> tuple[bool, list]:
    """
    Check whether the raw result from the previous tool is or contains a
    top-level list that needs human selection.

    Returns (is_list, items).
    """
    if isinstance(previous_tool_result, list):
        return True, previous_tool_result

    if isinstance(previous_tool_result, dict):
        for key in ("results", "items", "data", "list", "records", "entries"):
            val = previous_tool_result.get(key)
            if isinstance(val, list) and len(val) > 1:
                return True, val

    return False, []


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


class HITLDetector:
    """
    Determines which (if any) HITL scenario applies for a tool execution.

    All public methods are pure (no side-effects) so they can be called
    safely from both sync and async contexts.
    """

    # ------------------------------------------------------------------
    # Scenario 1 – List selection
    # ------------------------------------------------------------------

    @staticmethod
    def check_list_selection(
        previous_raw_result: Any,
        next_tool_schema: dict | None,
    ) -> dict | None:
        """
        Return a HITL context dict when the previous tool returned a list
        AND the next tool schema expects a single-item identifier.

        Returns None when no intervention is needed.
        """
        is_list, items = _previous_output_is_list(previous_raw_result)
        if not is_list or len(items) <= 1:
            return None

        # Check that the next tool actually needs a single value (not a list param)
        if next_tool_schema:
            required = next_tool_schema.get("required", [])
            # If ALL required params are arrays, skip HITL
            all_arrays = all(
                next_tool_schema.get("properties", {}).get(p, {}).get("type") == "array"
                for p in required
            )
            if all_arrays:
                return None

        logger.info(
            f"[HITL] LIST_SELECTION detected: {len(items)} items need user selection"
        )
        return {
            "scenario": HITLScenario.LIST_SELECTION,
            "message": (
                f"The previous tool returned {len(items)} items. "
                "Please select one to pass to the next tool."
            ),
            "items": items,
            "total_items": len(items),
        }

    # ------------------------------------------------------------------
    # Scenario 2 – Missing required input
    # ------------------------------------------------------------------

    @staticmethod
    def check_missing_input(
        tool_name: str,
        tool_schema: dict | None,
        resolved_args: dict,
    ) -> dict | None:
        """
        Return a HITL context dict when required tool parameters could not
        be resolved from context.

        Returns None when all required params are present.
        """
        if not tool_schema:
            return None

        missing = _schema_missing_required_params(tool_schema, resolved_args)
        if not missing:
            return None

        properties = tool_schema.get("properties", {})
        missing_details = []
        for param in missing:
            prop = properties.get(param, {})
            missing_details.append(
                {
                    "name": param,
                    "type": prop.get("type", "string"),
                    "description": prop.get("description", ""),
                    "enum": prop.get("enum"),
                }
            )

        logger.info(f"[HITL] MISSING_INPUT for tool '{tool_name}': {missing}")
        return {
            "scenario": HITLScenario.MISSING_INPUT,
            "message": (
                f"Tool '{tool_name}' requires input that could not be resolved automatically. "
                "Please provide the missing values."
            ),
            "tool_name": tool_name,
            "missing_params": missing_details,
        }

    # ------------------------------------------------------------------
    # Scenario 3 – File upload
    # ------------------------------------------------------------------

    @staticmethod
    def check_file_upload(
        tool_name: str,
        tool_schema: dict | None,
        presigned_data: dict | None,
    ) -> dict | None:
        """
        Return a HITL context dict when the tool expects a file upload but
        no presigned_data was provided by the caller.

        Returns None when the file is already available or not required.
        """
        if not tool_schema:
            return None

        file_params = _schema_has_file_params(tool_schema)
        if not file_params:
            return None

        # If presigned_data is already supplied, no HITL needed
        if presigned_data and presigned_data.get("content"):
            logger.info(
                f"[HITL] FILE_UPLOAD skipped for '{tool_name}': presigned_data already present"
            )
            return None

        properties = tool_schema.get("properties", {})
        param_details = []
        for fp in file_params:
            prop = properties.get(fp, {})
            param_details.append(
                {
                    "name": fp,
                    "type": prop.get("type", "binary"),
                    "description": prop.get("description", ""),
                    "accept": prop.get("accept", "*/*"),
                }
            )

        logger.info(
            f"[HITL] FILE_UPLOAD detected for tool '{tool_name}': params={file_params}"
        )
        return {
            "scenario": HITLScenario.FILE_UPLOAD,
            "message": (
                f"Tool '{tool_name}' requires a file upload before it can execute. "
                "Please upload the required file."
            ),
            "tool_name": tool_name,
            "file_params": param_details,
        }

    # ------------------------------------------------------------------
    # Scenario 4 – Conversational
    # ------------------------------------------------------------------

    @staticmethod
    def check_conversational(
        tool_name: str,
        tool_description: str | None,
        tool_schema: dict | None,
    ) -> dict | None:
        """
        Return a HITL context dict when the tool is interactive /
        conversational by nature.

        Returns None when the tool is non-interactive.
        """
        description = (tool_description or "").lower()

        if any(phrase in description for phrase in _CONVERSATIONAL_PHRASES):
            logger.info(
                f"[HITL] CONVERSATIONAL detected from description for '{tool_name}'"
            )
            return {
                "scenario": HITLScenario.CONVERSATIONAL,
                "message": (
                    f"Tool '{tool_name}' is conversational and needs your input to proceed."
                ),
                "tool_name": tool_name,
                "prompt": tool_description or "",
            }

        # Also check property descriptions
        if tool_schema:
            for prop_name, prop_schema in tool_schema.get("properties", {}).items():
                prop_desc = str(prop_schema.get("description", "")).lower()
                if any(phrase in prop_desc for phrase in _CONVERSATIONAL_PHRASES):
                    logger.info(
                        f"[HITL] CONVERSATIONAL detected from schema property "
                        f"'{prop_name}' for tool '{tool_name}'"
                    )
                    return {
                        "scenario": HITLScenario.CONVERSATIONAL,
                        "message": (
                            f"Tool '{tool_name}' needs conversational input for '{prop_name}'."
                        ),
                        "tool_name": tool_name,
                        "prompt": prop_desc,
                    }

        return None

    # ------------------------------------------------------------------
    # Scenario 5 – Approval
    # ------------------------------------------------------------------

    @staticmethod
    def check_approval(
        tool_name: str,
        tool_description: str | None,
        agent_runtime: dict | None,
    ) -> dict | None:
        """
        Return a HITL context dict when human approval is required either
        because the agent runtime config explicitly requests it or the tool
        description contains approval keywords.

        Returns None when no approval is needed.
        """
        # Explicit config wins
        if agent_runtime:
            hitl_cfg = agent_runtime.get("hitl") or agent_runtime.get(
                "http_config", {}
            ).get("hitl", {})
            if hitl_cfg and hitl_cfg.get("requires_approval"):
                mode = hitl_cfg.get("approval_mode", "pre")
                logger.info(
                    f"[HITL] APPROVAL (config-driven) for '{tool_name}', mode={mode}"
                )
                return {
                    "scenario": HITLScenario.APPROVAL,
                    "message": hitl_cfg.get(
                        "prompt",
                        f"Tool '{tool_name}' requires human approval before execution.",
                    ),
                    "tool_name": tool_name,
                    "approval_mode": mode,
                    "timeout_hours": hitl_cfg.get("approval_timeout_hours", 24),
                }

        # Phrase heuristic on description — only fires when the description
        # explicitly states the tool requires human sign-off as a workflow gate.
        description = (tool_description or "").lower()
        if any(phrase in description for phrase in _APPROVAL_PHRASES):
            logger.info(f"[HITL] APPROVAL (description-driven) for '{tool_name}'")
            return {
                "scenario": HITLScenario.APPROVAL,
                "message": (
                    f"Tool '{tool_name}' requires human approval before execution. "
                    "Please confirm to proceed."
                ),
                "tool_name": tool_name,
                "approval_mode": "pre",
                "timeout_hours": 24,
            }

        return None

    # ------------------------------------------------------------------
    # Scenario 6 – Tool failure
    # ------------------------------------------------------------------

    @staticmethod
    def check_tool_failure(
        tool_name: str,
        error: Exception | str,
        retry_count: int = 0,
        max_retries: int = 1,
    ) -> dict | None:
        """
        Return a HITL context dict when a tool has failed and retries are
        exhausted, so a human must decide whether to retry, skip, or abort.

        Returns None when retries are still available (caller should retry).
        """
        if retry_count < max_retries:
            return None

        error_msg = str(error)
        logger.info(
            f"[HITL] TOOL_FAILURE for '{tool_name}' after {retry_count} retries: {error_msg}"
        )
        return {
            "scenario": HITLScenario.TOOL_FAILURE,
            "message": (
                f"Tool '{tool_name}' failed after {retry_count} attempt(s). "
                "Choose how to proceed: retry, skip, or abort."
            ),
            "tool_name": tool_name,
            "error": error_msg,
            "options": ["retry", "skip", "abort"],
        }

    # ------------------------------------------------------------------
    # Convenience: run ALL checks in priority order
    # ------------------------------------------------------------------

    @classmethod
    def detect(
        cls,
        *,
        tool_name: str,
        tool_description: str | None = None,
        tool_schema: dict | None = None,
        resolved_args: dict | None = None,
        previous_raw_result: Any = None,
        next_tool_schema: dict | None = None,
        agent_runtime: dict | None = None,
        presigned_data: dict | None = None,
        tool_error: Exception | str | None = None,
        retry_count: int = 0,
        max_retries: int = 1,
    ) -> dict | None:
        """
        Run all six HITL checks in priority order and return the first
        context dict that fires, or None if no intervention is needed.

        Priority:
          TOOL_FAILURE > APPROVAL > FILE_UPLOAD > MISSING_INPUT > CONVERSATIONAL > LIST_SELECTION
        """
        if tool_error is not None:
            result = cls.check_tool_failure(
                tool_name, tool_error, retry_count, max_retries
            )
            if result:
                return result

        result = cls.check_approval(tool_name, tool_description, agent_runtime)
        if result:
            return result

        result = cls.check_file_upload(tool_name, tool_schema, presigned_data)
        if result:
            return result

        result = cls.check_missing_input(tool_name, tool_schema, resolved_args or {})
        if result:
            return result

        result = cls.check_conversational(tool_name, tool_description, tool_schema)
        if result:
            return result

        result = cls.check_list_selection(previous_raw_result, next_tool_schema)
        if result:
            return result

        return None
