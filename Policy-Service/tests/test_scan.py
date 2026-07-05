"""Tests for Stage-1 /v1/scan orchestration."""
from __future__ import annotations

import asyncio

from server.models import PolicyBindingRef, ScanDocument, ScanOptions, ScanRequest
from server.scan import _split_bindings, run_scan


def test_split_bindings_raw_and_vector():
    bindings = [
        PolicyBindingRef(
            policy_id="pol_upload_pii",
            stage="upload",
            rule_type="pii_scan",
            signal_class="raw",
        ),
        PolicyBindingRef(
            policy_id="pol_ingestion_duplicate",
            stage="ingestion",
            rule_type="duplicate_content",
            signal_class="graph",
        ),
    ]
    raw, vector = _split_bindings(bindings)
    assert len(raw) == 1
    assert len(vector) == 1
    assert raw[0].policy_id == "pol_upload_pii"


def test_scan_no_bindings():
    resp = asyncio.run(
        run_scan(
            ScanRequest(tenant_id="em_tenant_1", collection="demo", policy_bindings=[]),
        )
    )
    assert "No policies attached" in resp.message


def test_scan_vector_needs_cognify():
    req = ScanRequest(
        tenant_id="em_tenant_1",
        collection="demo",
        policy_bindings=[
            PolicyBindingRef(
                policy_id="pol_ingestion_duplicate",
                stage="ingestion",
                rule_type="duplicate_content",
                signal_class="graph",
            ),
        ],
        documents=[],
        context={"cognify_status": "pending"},
        options=ScanOptions(run_raw=False),
    )
    resp = asyncio.run(run_scan(req))
    assert resp.needs_vector_pipeline
    assert resp.phases[0].skipped_reason
