"""Tests for extended CPE rules."""
from server.engine.rules import (
    eval_allowed_filetypes,
    eval_duplicate_content,
    eval_pii_scan,
    eval_relevance_threshold,
    eval_stale_content,
)
from server.models import EvaluateInput


def test_allowed_filetypes_blocks_unknown_ext():
    inputs = [EvaluateInput(input_id="1", filename="data.exe", extension="exe")]
    v = eval_allowed_filetypes(
        inputs, {"extensions": ["pdf", "txt"]}, severity_default="critical"
    )
    assert len(v) == 1
    assert v[0].rule == "allowed_filetypes"


def test_pii_scan_detects_email():
    inputs = [
        EvaluateInput(
            input_id="1",
            filename="notes.txt",
            extension="txt",
            text_preview="contact bob@acme.com today",
        )
    ]
    v = eval_pii_scan(inputs, {"entities": ["email"]}, severity_default="critical")
    assert len(v) == 1


def test_duplicate_content_from_context():
    ctx = {
        "duplicate_groups": [{"kind": "intra_document", "detail": "dup doc"}],
        "semantic_clusters": [],
    }
    v = eval_duplicate_content([], {}, context=ctx, severity_default="medium")
    assert len(v) == 1


def test_stale_content_from_context():
    ctx = {"cognify_status": "succeeded", "age_days": 100, "collection_name": "c1"}
    v = eval_stale_content([], {"stale_days": 90}, context=ctx, severity_default="high")
    assert len(v) == 1


def test_relevance_threshold_flags_low_scores():
    inputs = [
        EvaluateInput(input_id="chunk-0", kind="chunk", score=0.85),
        EvaluateInput(input_id="chunk-1", kind="chunk", score=0.55),
    ]
    v = eval_relevance_threshold(
        inputs, {"min_score": 0.72}, severity_default="medium"
    )
    assert len(v) == 1
    assert v[0].rule == "relevance_threshold"
    assert v[0].document == "chunk-1"


def test_relevance_threshold_skips_unscored_chunks():
    inputs = [EvaluateInput(input_id="chunk-0", kind="chunk")]
    v = eval_relevance_threshold(
        inputs, {"min_score": 0.72}, severity_default="medium"
    )
    assert len(v) == 0
