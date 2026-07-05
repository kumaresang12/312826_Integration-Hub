"""Tests for cognify policy gate (stage-based: requires all attached stages done)."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from server.policy_client import PolicyEngineError
from server.policy_pipeline import validate_cognify_policy_gate


def _make_rec(bindings):
    return {"policy_bindings": bindings}


def _upload_binding(policy_id="p1"):
    return {"policy_id": policy_id, "stage": "upload", "signal_class": "raw", "enabled": True}


def _ingestion_binding(policy_id="p2"):
    return {"policy_id": policy_id, "stage": "ingestion", "signal_class": "vector", "enabled": True}


def test_cognify_blocked_when_upload_stage_missing():
    """Gate blocks when a file has no scan state at all (never scanned)."""
    rec = _make_rec([_upload_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            with patch(
                "server.policy_pipeline.em_store.list_files",
                new=AsyncMock(return_value=[
                    {"filename": "a.pdf", "pipeline_status": "draft"},
                ]),
            ), patch(
                "server.policy_pipeline.scan_store.get_scan_state",
                new=AsyncMock(return_value=None),
            ):
                with pytest.raises(PolicyEngineError, match="missing stage.*upload"):
                    await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_blocked_when_ingestion_stage_missing():
    """Gate blocks when ingestion policies attached but only upload stage done."""
    rec = _make_rec([_upload_binding(), _ingestion_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            with patch(
                "server.policy_pipeline.em_store.list_files",
                new=AsyncMock(return_value=[
                    {"filename": "a.pdf", "pipeline_status": "raw_scanned"},
                ]),
            ), patch(
                "server.policy_pipeline.scan_store.get_scan_state",
                new=AsyncMock(return_value={"stages_done": ["upload"], "content_hash": "abc"}),
            ):
                with pytest.raises(PolicyEngineError, match="missing stage.*ingestion"):
                    await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_blocked_on_blocking_alerts():
    """Gate blocks when all stages done but blocking alerts exist."""
    rec = _make_rec([_upload_binding(), _ingestion_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            with patch(
                "server.policy_pipeline.em_store.list_files",
                new=AsyncMock(return_value=[
                    {"filename": "a.pdf", "pipeline_status": "raw_scanned"},
                ]),
            ), patch(
                "server.policy_pipeline.scan_store.get_scan_state",
                new=AsyncMock(return_value={"stages_done": ["upload", "ingestion"], "content_hash": "abc"}),
            ), patch(
                "server.policy_pipeline.alerts_store.count_open_blocking_alerts_for_collection",
                new=AsyncMock(return_value=2),
            ):
                with pytest.raises(PolicyEngineError, match="blocking alert"):
                    await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_allowed_all_stages_done_no_blocking_alerts():
    """Gate allows when all required stages done and only flag/PII alerts exist."""
    rec = _make_rec([_upload_binding(), _ingestion_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            with patch(
                "server.policy_pipeline.em_store.list_files",
                new=AsyncMock(return_value=[
                    {"filename": "a.pdf", "pipeline_status": "raw_scanned"},
                ]),
            ), patch(
                "server.policy_pipeline.scan_store.get_scan_state",
                new=AsyncMock(return_value={"stages_done": ["upload", "ingestion"], "content_hash": "abc"}),
            ), patch(
                "server.policy_pipeline.alerts_store.count_open_blocking_alerts_for_collection",
                new=AsyncMock(return_value=0),
            ):
                await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_allowed_upload_only_policy():
    """Gate allows with only upload policies when upload stage done."""
    rec = _make_rec([_upload_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            with patch(
                "server.policy_pipeline.em_store.list_files",
                new=AsyncMock(return_value=[
                    {"filename": "a.pdf", "pipeline_status": "raw_scanned"},
                ]),
            ), patch(
                "server.policy_pipeline.scan_store.get_scan_state",
                new=AsyncMock(return_value={"stages_done": ["upload"], "content_hash": "abc"}),
            ), patch(
                "server.policy_pipeline.alerts_store.count_open_blocking_alerts_for_collection",
                new=AsyncMock(return_value=0),
            ):
                await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_gate_off_when_policy_scan_disabled():
    """Gate is a no-op when EM_POLICY_SCAN_ENABLED=false."""
    rec = _make_rec([_upload_binding()])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = False
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())


def test_cognify_gate_off_when_no_policies():
    """Gate is a no-op when no policies attached."""
    rec = _make_rec([])

    async def _run():
        with patch("server.policy_pipeline.settings") as mock_settings:
            mock_settings.policy_scan_enabled = True
            mock_settings.policy_engine_enabled = True
            mock_settings.draft_store_enabled = True
            await validate_cognify_policy_gate("col-a", rec)

    asyncio.run(_run())
