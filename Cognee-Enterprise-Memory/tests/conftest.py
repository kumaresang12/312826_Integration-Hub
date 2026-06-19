"""Pytest bootstrap for the EM test suite.

* Makes the ``server`` package importable when running pytest from anywhere.
* Stubs ``asyncpg`` when it isn't installed so the **pure-logic** unit tests
  (detectors / pii / policy / service helpers) can import the package without a
  real Postgres driver. Tests that actually hit the DB are skipped/avoided.
"""
import importlib.util
import os
import sys
import types

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


# ── asyncpg stub (only if the real driver is absent) ──────────────────
if importlib.util.find_spec("asyncpg") is None:
    _stub = types.ModuleType("asyncpg")

    class _StubAny:
        """Stands in for any asyncpg attribute (type hints, factories, …)."""

        def __init__(self, *a, **k):
            pass

        def __call__(self, *a, **k):
            return self

    def _module_getattr(_name: str):
        return _StubAny

    _stub.__getattr__ = _module_getattr  # type: ignore[attr-defined]
    sys.modules["asyncpg"] = _stub
