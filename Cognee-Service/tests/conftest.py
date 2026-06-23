"""Pytest bootstrap for the Cognee-Service test suite.

Makes the service root importable (so ``import upstream_ext.*`` works) when
running pytest from anywhere. The vendored Milvus adapters import ``pymilvus``
and ``cognee`` at module load, so tests that touch them ``importorskip`` those
deps and run only in the cognee venv.
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
