"""
FastAPI security dependency for Integration Hub.

Supports multiple authentication methods controlled by ``AUTH_METHOD`` env var:

  - ``keycloak`` (default): Full Keycloak JWT validation with RS256 signature,
    audience, issuer, and expiry checks.
  - ``api_key``: Simple x-api-key header validation against a configured list.
  - ``none``: No authentication (local development only).

Usage in an endpoint::

    from auth import TokenClaims, get_token_claims

    @app.post("/v1/chat/completions")
    async def chat_completions(
        token_claims: TokenClaims = Depends(get_token_claims),
        ...
    ):
        user_id  = token_claims.user_id
        realm_id = token_claims.realm_id
        # Pass token_str downstream for OBO token exchange:
        subject_token = token_claims.token_str

Environment variables
---------------------
AUTH_METHOD        Authentication method: keycloak | api_key | none
                   Default: keycloak
X_API_KEYS         Comma-separated list of valid API keys (required for api_key mode)
KEYCLOAK_ENABLED   Legacy toggle (deprecated, use AUTH_METHOD=none instead)
"""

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
AUTH_METHOD: str = os.getenv("AUTH_METHOD", "keycloak").lower().strip()

X_API_KEYS: set[str] = {
    k.strip()
    for k in os.getenv("X_API_KEYS", "").split(",")
    if k.strip()
}

logger = logging.getLogger(__name__)

# ── Security Schemes ────────────────────────────────────────────────────────────
# HTTPBearer for Keycloak JWT tokens
_bearer = HTTPBearer(auto_error=True)
_bearer_optional = HTTPBearer(auto_error=False)

# APIKeyHeader for x-api-key authentication
_api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)


@dataclass
class TokenClaims:
    """Verified JWT claims extracted from the incoming Bearer token.

    Attributes:
        realm_id:  Keycloak realm name resolved from the JWT issuer (e.g. ``eng-sandbox1``).
        user_id:   Subject identifier (``sub`` claim).
        token_str: Raw JWT string — kept for downstream OBO token exchange calls.
        raw:       Full decoded JWT payload for advanced use cases.
    """

    realm_id: str
    user_id: str
    token_str: str
    raw: dict = field(repr=False)


def _extract_realm(payload: dict) -> str:
    """Resolve the Keycloak realm name from JWT payload.

    Priority order:
    1. ``realm`` claim (explicit)
    2. ``tid`` claim
    3. Parse realm name from the issuer URL: ``.../realms/<realm>``
    """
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
    3. Default: 'keycloak'
    """
    if AUTH_METHOD in ("keycloak", "api_key", "none"):
        return AUTH_METHOD

    if not KEYCLOAK_ENABLED:
        return "none"

    return "keycloak"


def _get_bearer_dependency():
    """Return appropriate bearer dependency based on auth method."""
    method = _resolve_auth_method()
    if method == "keycloak":
        return _bearer
    return _bearer_optional


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(_get_bearer_dependency),
    api_key: str | None = Depends(_api_key_header),
) -> TokenClaims:
    """FastAPI dependency — validates auth based on AUTH_METHOD and returns claims.

    Authentication methods (AUTH_METHOD env var):
        keycloak (default): Full Keycloak JWT validation (RS256, audience, issuer, expiry)
        api_key:            Simple x-api-key header validation
        none:               No authentication (local dev only)

    Legacy support:
        KEYCLOAK_ENABLED=false is treated as AUTH_METHOD=none

    Raises:
        HTTPException 401: Missing or invalid credentials.
        HTTPException 403: Role check denies the request (keycloak mode only).
        HTTPException 400: Required claims cannot be resolved (keycloak mode only).
    """
    auth_method = _resolve_auth_method()

    # ── AUTH_METHOD=none: No authentication ─────────────────────────────────────
    if auth_method == "none":
        logger.warning(
            "[AUTH] Authentication is DISABLED (AUTH_METHOD=none). "
            "Do NOT use this in production."
        )
        return TokenClaims(
            realm_id="local",
            user_id="anonymous",
            token_str="",
            raw={"auth_method": "none"},
        )

    # ── AUTH_METHOD=api_key: x-api-key header validation ────────────────────────
    if auth_method == "api_key":
        if not X_API_KEYS:
            logger.error(
                "[AUTH] AUTH_METHOD=api_key but X_API_KEYS is not configured"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="API key authentication is not configured",
            )

        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing x-api-key header",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        if api_key not in X_API_KEYS:
            logger.warning("[AUTH] Invalid API key provided (key hint: %s...)", api_key[:8])
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        logger.info("[AUTH] API key authentication successful (key hint: %s...)", api_key[:8])
        return TokenClaims(
            realm_id="api-key",
            user_id=f"api-key-user",
            token_str="",
            raw={"auth_method": "api_key"},
        )

    # ── AUTH_METHOD=keycloak: Full JWT validation ───────────────────────────────
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()
    token_hint = token[:20] + "..." if len(token) > 20 else token
    logger.info(
        "==> [AUTH] JWT authentication flow started (token hint: %s)", token_hint
    )

    # --- Step 1/4: Validate JWT signature, audience, issuer and expiry ---
    logger.debug("  [1/4] Verifying JWT via Keycloak JWKS...")
    try:
        payload = validate_token(token)
    except ValueError as exc:
        logger.warning(
            "  [1/4] FAILED — Token validation error (hint: %s): %s", token_hint, exc
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    logger.debug(
        "  [1/4] Token valid — sub: %s, azp: %s", payload.get("sub"), payload.get("azp")
    )

    # --- Step 2/4: Extract realm and user identity ---
    logger.debug("  [2/4] Extracting realm and user identity...")
    realm_id = _extract_realm(payload)
    user_id = payload.get("sub") or payload.get("user_id") or payload.get("uid") or ""

    if not realm_id:
        logger.error(
            "realm_id could not be resolved from token claims — sub: %s, iss: %s",
            payload.get("sub"),
            payload.get("iss"),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="realm_id could not be resolved from token claims",
        )

    if not user_id:
        logger.error("user_id (sub) missing from token — iss: %s", payload.get("iss"))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id (sub) not found in token claims",
        )

    logger.debug("  [2/4] Identity resolved — realm: %s, user: %s", realm_id, user_id)

    # --- Step 3/4: Role-based policy gate ---
    logger.debug(
        "  [3/4] Running role-based policy check — sub: %s, resource: integration-hub...",
        user_id,
    )
    allowed = check_decision(payload, resource="integration-hub", action="access")
    if not allowed:
        logger.warning(
            "Access denied by role check — sub: %s, realm: %s",
            user_id,
            realm_id,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: insufficient role",
        )

    # --- Step 4/4: Auth flow complete ---
    logger.info(
        "  [4/4] ==> [AUTH] Auth complete — realm: %s, user: %s",
        realm_id,
        user_id,
    )
    return TokenClaims(realm_id=realm_id, user_id=user_id, token_str=token, raw=payload)
