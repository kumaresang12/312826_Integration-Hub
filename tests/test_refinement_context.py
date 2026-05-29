"""Tests for Method One refinement context formatting.

Tests _format_refinement_context which builds the system prompt injection
used during plan refinement — the current plan reference plus excluded
capabilities from the phase relevance filter.

The function is @staticmethod on JourneyBuilderService with no instance
dependencies, but importing the class triggers the full services import
chain (agent registry, planning service, etc.).  We load the function
from the module's source directly to avoid that.
"""

import ast
import sys
import types
from pathlib import Path

sys.path.insert(0, "src")

# Load the function without importing the module (avoids services/__init__.py)
_src = Path("src/reinvention_ai_integration_hub/services/journey_builder_service.py")
_tree = ast.parse(_src.read_text())

# Find the _format_refinement_context method inside JourneyBuilderService
_func_source = None
for node in ast.walk(_tree):
    if isinstance(node, ast.FunctionDef) and node.name == "_format_refinement_context":
        _func_source = ast.get_source_segment(_src.read_text(), node)
        break

assert _func_source is not None, "_format_refinement_context not found in source"

# Remove the @staticmethod decorator line and compile
_func_source = _func_source.replace("@staticmethod\n", "")
exec(compile(_func_source, "<test>", "exec"))
_format_refinement_context = locals()["_format_refinement_context"]


# ── Fixtures ──────────────────────────────────────────────────────────────────

SAMPLE_MATCHES = [
    {
        "phase": "Phase 1: Design & Implement",
        "SubPhase": "Data Migration",
        "step_name": "Plan Data Migration",
        "step_description": "Define migration strategy and timeline",
        "stepNumber": "Step: 1",
    },
    {
        "phase": "Phase 1: Design & Implement",
        "SubPhase": "Data Migration",
        "step_name": "Execute Data Migration",
        "step_description": "Run migration scripts and validate",
        "stepNumber": "Step: 2",
    },
    {
        "phase": "Phase 1: Design & Implement",
        "SubPhase": "Quality Engineering",
        "step_name": "Plan Testing",
        "step_description": "Define test strategy",
        "stepNumber": "Step: 3",
    },
]

SAMPLE_EXCLUDED = {
    "selected_sa": "sap-core",
    "all_groups": [
        "Blueprint", "Change & Human Experience Definition",
        "Data Migration", "Design", "Quality Engineering",
    ],
    "excluded_steps": [
        {
            "stepName": "Define Change",
            "methodGroup": "Change & Human Experience Definition",
            "stepDescription": "Define change strategy and stakeholder analysis",
        },
        {
            "stepName": "Define Communication",
            "methodGroup": "Change & Human Experience Definition",
            "stepDescription": "Plan communication approach for transformation",
        },
        {
            "stepName": "Define Architecture Blueprint",
            "methodGroup": "Blueprint",
            "stepDescription": "Document architecture blueprint",
        },
    ],
}


# ── Current plan section ──────────────────────────────────────────────────────


class TestCurrentPlanSection:

    def test_includes_preserve_instruction(self):
        result = _format_refinement_context(SAMPLE_MATCHES)
        assert "[CURRENT PLAN - PRESERVE EXACTLY]" in result
        assert "Do not rename, reword, reorder, or remove" in result

    def test_includes_all_step_names(self):
        result = _format_refinement_context(SAMPLE_MATCHES)
        assert "Plan Data Migration" in result
        assert "Execute Data Migration" in result
        assert "Plan Testing" in result

    def test_includes_descriptions(self):
        result = _format_refinement_context(SAMPLE_MATCHES)
        assert "Define migration strategy and timeline" in result
        assert "Run migration scripts and validate" in result

    def test_groups_by_phase_and_subphase(self):
        result = _format_refinement_context(SAMPLE_MATCHES)
        assert "**Phase 1: Design & Implement**" in result
        assert "Data Migration:" in result
        assert "Quality Engineering:" in result

    def test_empty_matches_skips_section(self):
        result = _format_refinement_context([])
        assert "[CURRENT PLAN" not in result

    def test_handles_alternative_field_names(self):
        """Matches from different code paths use different field names."""
        alt_matches = [
            {
                "Phase": "Phase 1: Discover",
                "sub_phase": "Discovery",
                "stepName": "Assess",
                "description": "Run assessment",
            },
        ]
        result = _format_refinement_context(alt_matches)
        assert "Assess" in result
        assert "Run assessment" in result
        assert "Phase 1: Discover" in result


# ── Excluded capabilities section ─────────────────────────────────────────────


class TestExcludedCapabilitiesSection:

    def test_includes_additional_capabilities_header(self):
        result = _format_refinement_context(SAMPLE_MATCHES, SAMPLE_EXCLUDED)
        assert "[ADDITIONAL CAPABILITIES IN SAP-CORE]" in result

    def test_includes_excluded_step_names_and_descriptions(self):
        result = _format_refinement_context(SAMPLE_MATCHES, SAMPLE_EXCLUDED)
        assert "Define Change" in result
        assert "Define change strategy and stakeholder analysis" in result
        assert "Define Communication" in result

    def test_groups_excluded_by_method_group(self):
        result = _format_refinement_context(SAMPLE_MATCHES, SAMPLE_EXCLUDED)
        assert "Change & Human Experience Definition (2 methods):" in result
        assert "Blueprint (1 methods):" in result

    def test_includes_all_groups_list(self):
        result = _format_refinement_context(SAMPLE_MATCHES, SAMPLE_EXCLUDED)
        assert "Complete list of method groups in sap-core:" in result
        assert "Data Migration" in result
        assert "Change & Human Experience Definition" in result

    def test_includes_usage_instructions(self):
        result = _format_refinement_context(SAMPLE_MATCHES, SAMPLE_EXCLUDED)
        assert "ADD capabilities" in result
        assert "WHAT ELSE IS AVAILABLE" in result
        assert "reasonable response" in result

    def test_no_excluded_skips_section(self):
        result = _format_refinement_context(SAMPLE_MATCHES, None)
        assert "[ADDITIONAL CAPABILITIES" not in result
        assert "[CURRENT PLAN" in result

    def test_excluded_with_empty_steps_skips_methods_section(self):
        result = _format_refinement_context(
            SAMPLE_MATCHES,
            {"selected_sa": "sap-core", "all_groups": [], "excluded_steps": []},
        )
        assert "[ADDITIONAL CAPABILITIES" not in result

    def test_excluded_step_without_description(self):
        excl = {
            "selected_sa": "test-sa",
            "all_groups": ["Group A"],
            "excluded_steps": [
                {"stepName": "No Desc Step", "methodGroup": "Group A"},
            ],
        }
        result = _format_refinement_context([], excl)
        assert "  - No Desc Step" in result
        assert "No Desc Step:" not in result


# ── _find_excluded_capabilities_in_history tests ─────────────────────────────

import json
import re

# Extract the function the same way as _format_refinement_context
_find_func_source = None
for _node in ast.walk(_tree):
    if isinstance(_node, ast.FunctionDef) and _node.name == "_find_excluded_capabilities_in_history":
        _find_func_source = ast.get_source_segment(_src.read_text(), _node)
        break

assert _find_func_source is not None, "_find_excluded_capabilities_in_history not found in source"
_find_func_source = _find_func_source.replace("@staticmethod\n", "")
exec(compile(_find_func_source, "<test>", "exec"))
_find_excluded_capabilities_in_history = locals()["_find_excluded_capabilities_in_history"]


class _FakeMessage:
    """Minimal message object for testing."""
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


class TestFindExcludedCapabilitiesInHistory:

    def test_finds_excluded_in_older_payload(self):
        """Recovers excluded_capabilities from an older payload when the newest lacks them."""
        excl = {
            "selected_sa": "sap-core",
            "all_groups": ["Data Migration", "Change Mgmt"],
            "excluded_steps": [
                {"stepName": "Define Change Strategy", "methodGroup": "Change Mgmt", "stepDescription": "Develop..."},
            ],
        }
        old_payload = {"matches": [{"step_name": "x"}], "excluded_capabilities": excl}
        new_payload = {"matches": [{"step_name": "y"}]}  # no excluded_capabilities

        messages = [
            _FakeMessage("user", "help with SAP"),
            _FakeMessage("assistant", f"Plan here\n\n<!-- EXECUTION_PAYLOAD ```json\n{json.dumps(old_payload)}\n``` -->"),
            _FakeMessage("user", "approve"),
            _FakeMessage("assistant", f"Approved\n\n<!-- EXECUTION_PAYLOAD ```json\n{json.dumps(new_payload)}\n``` -->"),
        ]

        result = _find_excluded_capabilities_in_history(messages)
        assert result is not None
        assert result["selected_sa"] == "sap-core"
        assert len(result["excluded_steps"]) == 1

    def test_returns_newest_excluded(self):
        """When multiple payloads have excluded_capabilities, returns the newest."""
        excl_old = {
            "selected_sa": "old-sa",
            "excluded_steps": [{"stepName": "Old Step", "methodGroup": "G"}],
        }
        excl_new = {
            "selected_sa": "new-sa",
            "excluded_steps": [{"stepName": "New Step", "methodGroup": "G"}],
        }

        messages = [
            _FakeMessage("assistant", f"<!-- EXECUTION_PAYLOAD ```json\n{json.dumps({'matches': [], 'excluded_capabilities': excl_old})}\n``` -->"),
            _FakeMessage("assistant", f"<!-- EXECUTION_PAYLOAD ```json\n{json.dumps({'matches': [], 'excluded_capabilities': excl_new})}\n``` -->"),
        ]

        result = _find_excluded_capabilities_in_history(messages)
        assert result is not None
        assert result["selected_sa"] == "new-sa"

    def test_returns_none_when_no_excluded(self):
        """Returns None when no payload has excluded_capabilities."""
        payload = {"matches": [{"step_name": "x"}]}
        messages = [
            _FakeMessage("assistant", f"<!-- EXECUTION_PAYLOAD ```json\n{json.dumps(payload)}\n``` -->"),
        ]
        result = _find_excluded_capabilities_in_history(messages)
        assert result is None

    def test_returns_none_for_empty_history(self):
        """Returns None for empty message list."""
        result = _find_excluded_capabilities_in_history([])
        assert result is None

    def test_skips_malformed_json(self):
        """Skips payloads with unparseable JSON without crashing."""
        excl = {
            "selected_sa": "good-sa",
            "excluded_steps": [{"stepName": "Step", "methodGroup": "G"}],
        }
        messages = [
            _FakeMessage("assistant", "<!-- EXECUTION_PAYLOAD ```json\n{broken json\n``` -->"),
            _FakeMessage("assistant", f"<!-- EXECUTION_PAYLOAD ```json\n{json.dumps({'excluded_capabilities': excl})}\n``` -->"),
        ]
        result = _find_excluded_capabilities_in_history(messages)
        assert result is not None
        assert result["selected_sa"] == "good-sa"
