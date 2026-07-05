"""Tests for Action → enforcement mapping."""
from server.action_map import (
    aggregate_from_enforcement,
    enforcement_for_action,
)


def test_block_action_maps_to_block():
    assert enforcement_for_action("block") == "block"


def test_log_action_maps_to_allow():
    assert enforcement_for_action("log") == "allow"


def test_flag_redact_maps_to_alert():
    assert enforcement_for_action("flag_redact") == "alert"


def test_aggregate_prefers_block():
    assert aggregate_from_enforcement(["allow", "alert", "block"]) == "block"


def test_log_violation_aggregate_stays_allow():
    assert aggregate_from_enforcement(["allow"]) == "allow"
