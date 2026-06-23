"""Unit tests for the app_id / NodeSet partition plumbing.

Verifies the EM cognee backend forwards an ``app_id`` as ``node_set`` on
``/add`` (ingest tagging) and as ``node_name`` on ``/search`` (query scoping),
and that omitting it sends neither field (whole-dataset behaviour).

These are pure-plumbing tests: ``CogneeBackend._request`` is stubbed so no
upstream Cognee server is needed.
"""
from __future__ import annotations

import asyncio

import pytest

from server.backends.cognee import CogneeBackend
from server.config import settings


class _FakeResp:
    def __init__(self, payload):
        self.status_code = 200
        self._payload = payload
        self.text = ""

    def json(self):
        return self._payload


def _make_backend(capture: dict, payload):
    """A CogneeBackend whose _request records kwargs instead of doing HTTP."""
    backend = CogneeBackend()

    async def _fake_request(method, path, **kwargs):  # noqa: ANN001
        capture["method"] = method
        capture["path"] = path
        capture.update(kwargs)
        return _FakeResp(payload)

    backend._request = _fake_request  # type: ignore[assignment]
    return backend


# ── ingest (add_files) ────────────────────────────────────────────────
def test_add_files_forwards_node_set():
    cap: dict = {}
    backend = _make_backend(cap, {"status": "ok"})
    files = [("t.txt", b"hello world", "text/plain")]

    asyncio.run(backend.add_files("ams_tickets", files, node_set=["app1"]))

    data = cap["data"]
    assert data[settings.add_dataset_param] == "ams_tickets"
    assert data[settings.add_node_set_field] == ["app1"]


def test_add_files_without_node_set_omits_field():
    cap: dict = {}
    backend = _make_backend(cap, {"status": "ok"})
    files = [("t.txt", b"hello world", "text/plain")]

    asyncio.run(backend.add_files("ams_tickets", files))

    assert settings.add_node_set_field not in cap["data"]
    assert cap["data"][settings.add_dataset_param] == "ams_tickets"


# ── search ─────────────────────────────────────────────────────────────
def test_search_forwards_node_name():
    cap: dict = {}
    backend = _make_backend(cap, [])

    asyncio.run(
        backend.search("ams_tickets", "tickets today", node_name=["app2"])
    )

    body = cap["json_body"]
    assert body[settings.search_node_name_field] == ["app2"]
    assert body[settings.dataset_field] == ["ams_tickets"]


def test_search_without_node_name_omits_field():
    cap: dict = {}
    backend = _make_backend(cap, [])

    asyncio.run(backend.search("ams_tickets", "anything"))

    assert settings.search_node_name_field not in cap["json_body"]
