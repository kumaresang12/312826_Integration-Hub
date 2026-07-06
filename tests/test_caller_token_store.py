"""Unit tests for the execution-service ephemeral caller-token store.

The module is loaded directly by file path (like the marketplace auth test) so
it runs without triggering execution-service package import side effects. The
async Redis client is replaced with a tiny in-memory fake.
"""

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

_MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "execution_service"
    / "executor"
    / "caller_token_store.py"
)

_spec = importlib.util.spec_from_file_location(
    "execution_caller_token_store", _MODULE_PATH
)
cts = importlib.util.module_from_spec(_spec)
sys.modules["execution_caller_token_store"] = cts
_spec.loader.exec_module(cts)  # type: ignore[union-attr]


class _FakeRedis:
    """Minimal async Redis stand-in supporting set/get/delete with TTL capture."""

    def __init__(self):
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def set(self, key, value, ex=None):
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = ex

    async def get(self, key):
        return self.store.get(key)

    async def delete(self, key):
        self.store.pop(key, None)
        self.ttls.pop(key, None)


@pytest.fixture
def fake_redis(monkeypatch):
    client = _FakeRedis()
    monkeypatch.setattr(cts, "_client", client)
    monkeypatch.setattr(cts, "_get_client", lambda: client)
    cts._memory_store.clear()
    return client


def test_store_and_get_roundtrip(fake_redis):
    async def _run():
        await cts.store_caller_token("exec-123", "jwt-abc")
        return await cts.get_caller_token("exec-123")

    assert asyncio.run(_run()) == "jwt-abc"
    assert fake_redis.store["exec:caller_token:exec-123"] == "jwt-abc"
    # Default TTL applied.
    assert fake_redis.ttls["exec:caller_token:exec-123"] == cts.CALLER_TOKEN_TTL_SECONDS


def test_custom_ttl_is_applied(fake_redis):
    asyncio.run(cts.store_caller_token("exec-9", "tok", ttl_seconds=120))
    assert fake_redis.ttls["exec:caller_token:exec-9"] == 120


def test_get_missing_returns_none(fake_redis):
    assert asyncio.run(cts.get_caller_token("nope")) is None


def test_store_skips_empty_inputs(fake_redis):
    asyncio.run(cts.store_caller_token("", "tok"))
    asyncio.run(cts.store_caller_token("exec-1", ""))
    assert fake_redis.store == {}


def test_delete_removes_token(fake_redis):
    async def _run():
        await cts.store_caller_token("exec-7", "tok")
        await cts.delete_caller_token("exec-7")
        return await cts.get_caller_token("exec-7")

    assert asyncio.run(_run()) is None


def test_store_swallows_redis_errors(monkeypatch):
    class _Boom:
        async def set(self, *a, **k):
            raise RuntimeError("redis down")

    monkeypatch.setattr(cts, "_get_client", lambda: _Boom())
    cts._memory_store.clear()
    # Should not raise — start-of-execution must not fail on Redis outage.
    asyncio.run(cts.store_caller_token("exec-x", "tok"))
    assert asyncio.run(cts.get_caller_token("exec-x")) == "tok"


def test_memory_fallback_when_redis_get_fails(monkeypatch):
    cts._memory_store.clear()
    cts._memory_store["exec:caller_token:exec-mem"] = "memory-token"

    class _Boom:
        async def get(self, *a, **k):
            raise RuntimeError("redis down")

    monkeypatch.setattr(cts, "_get_client", lambda: _Boom())
    assert asyncio.run(cts.get_caller_token("exec-mem")) == "memory-token"
