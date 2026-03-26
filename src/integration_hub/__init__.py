"""Integration Hub: Anthropic-compatible forwarding service for Canvas.

Public API is intentionally small: import ``app`` for ASGI servers, or call ``create_app``
with optional configuration and an ``httpx.AsyncClient`` factory (e.g. in tests).
"""

from dotenv import load_dotenv

load_dotenv(override=True)

from .v2.api.app import app, create_app, create_v2_app  # noqa: E402

__all__ = ["app", "create_app", "create_v2_app"]
