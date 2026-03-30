"""
FastAPI security dependency for Integration Hub v2.

Supports multiple authentication methods controlled by ``AUTH_METHOD`` env var:

  - ``keycloak`` (default): Full Keycloak JWT validation with RS256 signature,
    audience, issuer, and expiry checks.
  - ``api_key``: Simple x-api-key / Bearer header validation against a configured list.
  - ``none``: No authentication (local development only).

Environment variables
---------------------
AUTH_METHOD        Authentication method: keycloak | api_key | none
                   Default: api_key
X_API_KEYS         Comma-separated list of valid API keys (required for api_key mode)
KEYCLOAK_ENABLED   Legacy toggle — false maps to AUTH_METHOD=none
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from .keycloak import (
    KEYCLOAK_ENABLED,
    check_decision,
    validate_token,
)

# ── Authentication Configuration ────────────────────────────────────────────────
AUTH_METHOD: str = os.getenv("AUTH_METHOD", "api_key").lower().strip()

X_API_KEYS: set[str] = {
    k.strip()
    for k in os.getenv("X_API_KEYS", "").split(",")
    if k.strip()
}

logger = logging.getLogger(__name__)

# ── Security Schemes ────────────────────────────────────────────────────────────
_bearer = HTTPBearer(auto_error=True)
_bearer_optional = HTTPBearer(auto_error=False)
_api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)


@dataclass
class TokenClaims:
    """Verified identity extracted from the incoming request.

    Attributes:
        realm_id:  Keycloak realm name (e.g. ``eng-sandbox1``), or ``"api-key"`` / ``"local"``.
        user_id:   Subject identifier from JWT ``sub``, or a synthetic value for other methods.
        token_str: Raw JWT string — kept for downstream OBO token exchange calls.
        raw:       Full decoded JWT payload for advanced use cases.
    """

    realm_id: str
    user_id: str
    token_str: str
    raw: dict = field(repr=False)


def _extract_realm(payload: dict) -> str:
    """Resolve the Keycloak realm name from JWT payload."""
    issuer: str = payload.get("iss", "")
    realm = (
        payload.get("realm")
        or payload.get("tid")
        or (issuer.rstrip("/").split("/realms/")[-1] if "/realms/" in issuer else None)
    )
    return str(realm).strip() if realm else ""


def _resolve_auth_method() -> str:
    """Determine the effective authentication method.

    Priority:
    1. AUTH_METHOD env var (keycloak | api_key | none)
    2. Legacy KEYCLOAK_ENABLED=false maps to 'none'
    3. Default: 'api_key'
    """
    if AUTH_METHOD in ("keycloak", "api_key", "none"):
        return AUTH_METHOD

    if not KEYCLOAK_ENABLED:
        return "none"

    return "api_key"


def _get_bearer_dependency():
    method = _resolve_auth_method()
    if method == "keycloak":
        return _bearer
    return _bearer_optional


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(_get_bearer_dependency),
    api_key: str | None = Depends(_api_key_header),
) -> TokenClaims:
    """FastAPI dependency — validates auth and returns claims.

    Raises:
        HTTPException 401: Missing or invalid credentials.
        HTTPException 403: Role check denies the request (keycloak mode only).
        HTTPException 400: Required claims cannot be resolved (keycloak mode only).
    """
    auth_method = _resolve_auth_method()

    # ── none: No authentication ──────────────────────────────────────────────────
    if auth_method == "none":
        logger.warning("[AUTH] Authentication is DISABLED (AUTH_METHOD=none). Do NOT use in production.")
        return TokenClaims(realm_id="local", user_id="anonymous", token_str="", raw={"auth_method": "none"})

    # ── api_key: x-api-key or Bearer <key> ──────────────────────────────────────
    if auth_method == "api_key":
        if not X_API_KEYS:
            logger.error("[AUTH] AUTH_METHOD=api_key but X_API_KEYS is not configured")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="API key authentication is not configured",
            )

        # Accept x-api-key header OR Authorization: Bearer <key>
        resolved_key = api_key
        if not resolved_key and credentials:
            resolved_key = credentials.credentials

        if not resolved_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing x-api-key or Authorization: Bearer header",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        if resolved_key not in X_API_KEYS:
            logger.warning("[AUTH] Invalid API key provided (hint: %s...)", resolved_key[:8])
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid x-api-key",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        logger.info("[AUTH] API key authentication successful")
        return TokenClaims(realm_id="api-key", user_id="api-key-user", token_str="", raw={"auth_method": "api_key"})

    # ── keycloak: Full JWT validation ────────────────────────────────────────────
    # Canvas Anthropic SDK sends x-api-key: <jwt> for LLM calls (/v1/messages).
    # Detect a JWT-shaped value in the x-api-key header (three dot-separated segments)
    # and treat it the same as Authorization: Bearer <jwt>.
    token: str | None = None
    if credentials:
        token = credentials.credentials.strip()
    elif api_key and api_key.count(".") == 2:
        token = api_key.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization: Bearer header or x-api-key JWT",
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.info("[AUTH] JWT authentication flow started")

    try:
        payload = validate_token(token)
    except ValueError as exc:
        logger.warning("[AUTH] Token validation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    realm_id = _extract_realm(payload)
    user_id = payload.get("sub") or payload.get("user_id") or payload.get("uid") or ""

    if not realm_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="realm_id could not be resolved from token claims",
        )

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id (sub) not found in token claims",
        )

    allowed = check_decision(payload, resource="integration-hub", action="access")
    if not allowed:
        logger.warning("[AUTH] Access denied by role check — sub: %s, realm: %s", user_id, realm_id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: insufficient role",
        )

    logger.info("[AUTH] Auth complete — realm: %s, user: %s", realm_id, user_id)
    return TokenClaims(realm_id=realm_id, user_id=user_id, token_str=token, raw=payload)
