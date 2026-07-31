"""Backward-compatible auth package re-exporting shared auth shim.

Uses lazy attribute loading to avoid circular imports during app startup.
"""

from importlib import import_module
from typing import Any

__all__ = [
    "KEYCLOAK_ENABLED",
    "AuthShimMiddleware",
    "TokenClaims",
    "get_token_claims",
    "exchange_token",
    "validate_token",
]


def __getattr__(name: str) -> Any:
    if name == "AuthShimMiddleware":
        return import_module("Common_Utility.reinvention_ai_auth_shim.fastapi_adapter").AuthShimMiddleware
    if name in {"TokenClaims", "get_token_claims"}:
        module = import_module("Common_Utility.reinvention_ai_auth_shim.dependency")
        return getattr(module, name)
    if name in {"KEYCLOAK_ENABLED", "exchange_token", "validate_token"}:
        module = import_module("Common_Utility.reinvention_ai_auth_shim.keycloak")
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
