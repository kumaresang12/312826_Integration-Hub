"""Unit tests for retrieval-time CPE integration."""
from __future__ import annotations

from server.policy_client import EvaluateResponse, PolicyResultOut, PolicyViolationOut
from server.retrieval_policy import (
    filter_chunks_by_evaluation,
    split_chunks_by_evaluation,
)


def test_filter_chunks_drops_low_relevance():
    chunks = [
        {"text": "good", "score": 0.9},
        {"text": "weak", "score": 0.4},
    ]
    resp = EvaluateResponse(
        request_id="r1",
        results=[
            PolicyResultOut(
                policy_id="pol_retrieval_relevance",
                status="violated",
                action="alert",
                violations=[
                    PolicyViolationOut(
                        rule="relevance_threshold",
                        severity="medium",
                        detail="below threshold",
                        document="chunk-1",
                        evidence={"score": 0.4, "min_score": 0.72},
                    )
                ],
            )
        ],
        aggregate_action="alert",
    )
    kept, dropped = filter_chunks_by_evaluation(chunks, resp)
    assert dropped == 1
    assert len(kept) == 1
    assert kept[0]["text"] == "good"


def _resp_drop_chunk1():
    return EvaluateResponse(
        request_id="r1",
        results=[
            PolicyResultOut(
                policy_id="pol_retrieval_relevance",
                status="violated",
                action="alert",
                violations=[
                    PolicyViolationOut(
                        rule="relevance_threshold",
                        severity="medium",
                        detail="Chunk 'weak' score 0.4000 below minimum 0.72",
                        document="chunk-1",
                        evidence={"score": 0.4, "min_score": 0.72},
                    )
                ],
            )
        ],
        aggregate_action="alert",
    )


def test_split_returns_removed_chunks_with_reason():
    chunks = [
        {"text": "good", "score": 0.9},
        {"text": "weak", "score": 0.4},
    ]
    kept, removed = split_chunks_by_evaluation(chunks, _resp_drop_chunk1())
    assert [c["text"] for c in kept] == ["good"]
    assert len(removed) == 1
    dropped = removed[0]
    assert dropped["text"] == "weak"
    assert dropped["score"] == 0.4
    assert dropped["filtered"] is True
    assert dropped["filtered_reason"]["rule"] == "relevance_threshold"
    assert dropped["filtered_reason"]["evidence"]["min_score"] == 0.72


def test_split_no_drops_returns_all_kept():
    chunks = [{"text": "a", "score": 0.9}]
    resp = EvaluateResponse(request_id="r2", results=[], aggregate_action="allow")
    kept, removed = split_chunks_by_evaluation(chunks, resp)
    assert len(kept) == 1
    assert removed == []
