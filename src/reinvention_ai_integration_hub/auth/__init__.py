"""Auth package for Integration Hub — Keycloak JWT validation and token exchange."""

from .dependency import TokenClaims, get_token_claims
from .fastapi_adapter import AuthShimMiddleware
from .keycloak import KEYCLOAK_ENABLED, exchange_token, validate_token

__all__ = [
    "KEYCLOAK_ENABLED",
    "AuthShimMiddleware",
    "TokenClaims",
    "get_token_claims",
    "exchange_token",
    "validate_token",
]
