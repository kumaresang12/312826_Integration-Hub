"""Unit tests for built-in policy rules."""
from __future__ import annotations

from server.engine.rules import eval_banned_filetype, eval_restricted_document
from server.models import EvaluateInput


def test_banned_filetype_blocks_exe():
    inputs = [
        EvaluateInput(
            input_id="f1",
            kind="file",
            filename="tool.exe",
            extension="exe",
        )
    ]
    violations = eval_banned_filetype(
        inputs, {"extensions": ["exe"]}, severity_default="critical"
    )
    assert len(violations) == 1
    assert violations[0].rule == "banned_filetype"


def test_restricted_document_matches_pattern():
    inputs = [
        EvaluateInput(
            input_id="f1",
            kind="file",
            filename="Confidential_plan.pdf",
        )
    ]
    violations = eval_restricted_document(
        inputs, {"patterns": ["confidential"]}, severity_default="high"
    )
    assert len(violations) == 1
    assert violations[0].rule == "restricted_document"
