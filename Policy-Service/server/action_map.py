"""Map spreadsheet policy Action → CPE enforcement behaviour."""
from __future__ import annotations

from typing import Literal

from .models import EnforcementAction, EnforcementConfig, PolicyAction

# Spreadsheet Action column → runtime enforcement (allow | alert | block)
_ACTION_ENFORCEMENT: dict[PolicyAction, EnforcementAction] = {
    "block": "block",
    "alert": "alert",
    "flag_redact": "alert",
    "flag_notify": "alert",
    "log": "allow",
}

_ACTION_LABELS: dict[PolicyAction, str] = {
    "block": "Block",
    "alert": "Alert",
    "flag_redact": "Flag & Redact",
    "flag_notify": "Flag & Notify",
    "log": "Flag & Log",
}


def enforcement_for_action(action: PolicyAction) -> EnforcementAction:
    return _ACTION_ENFORCEMENT.get(action, "alert")


def enforcement_config_for_action(action: PolicyAction) -> EnforcementConfig:
    return EnforcementConfig(on_violation=enforcement_for_action(action))


def sync_enforcement(action: PolicyAction, current: EnforcementConfig | None) -> EnforcementConfig:
    """Keep enforcement aligned with the template Action column."""
    expected = enforcement_for_action(action)
    if current and current.on_violation == expected:
        return current
    return EnforcementConfig(on_violation=expected)


def action_label(action: PolicyAction) -> str:
    return _ACTION_LABELS.get(action, action)


def should_block_aggregate(actions: list[EnforcementAction]) -> bool:
    return "block" in actions


def should_flag_aggregate(actions: list[EnforcementAction]) -> bool:
    return "alert" in actions


def aggregate_from_enforcement(actions: list[EnforcementAction]) -> Literal["allow", "alert", "block"]:
    if should_block_aggregate(actions):
        return "block"
    if should_flag_aggregate(actions):
        return "alert"
    return "allow"
