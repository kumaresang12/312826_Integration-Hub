"""
FastAPI security dependency for Integration Hub.

Validates the incoming Bearer token (issued by canvas-web-core) using
``validate_token()`` from the Keycloak module, runs the role-based decision
check, and returns a ``TokenClaims`` object that endpoint handlers can consume.

Auth modes (evaluated in order):
  1. API-key mode  — ``x-api-key`` header matches ``VALID_API_KEYS`` (comma-separated).
     No Bearer token required.  Suitable for VS Code extension / code-server deployments.
  2. Keycloak disabled (``KEYCLOAK_ENABLED=false``) — returns dummy claims for local dev.
  3. Keycloak enabled — full RS256 JWT validation.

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
"""

import logging
import os
from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .keycloak import (
    KEYCLOAK_ENABLED,
    check_decision,
    validate_token,
)

logger = logging.getLogger(__name__)

# ── API-key configuration ───────────────────────────────────────────────────
# Set VALID_API_KEYS to a comma-separated list of accepted keys.
# Example in .env:  VALID_API_KEYS=dev,my-secret-key
# When a request presents x-api-key: <key> that matches any entry here,
# it is treated as authenticated without requiring a Bearer token.
_VALID_API_KEYS: frozenset[str] = frozenset(
    k.strip()
    for k in os.getenv("VALID_API_KEYS", "dev").split(",")
    if k.strip()
)

# Shared HTTPBearer scheme — FastAPI infers the OpenAPI security requirement from
# this, so all endpoints that Depend on get_token_claims show the Authorize button.
_bearer = HTTPBearer(auto_error=True)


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


_bearer_optional = HTTPBearer(auto_error=False)


def get_token_claims(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        _bearer if KEYCLOAK_ENABLED else _bearer_optional
    ),
) -> TokenClaims:
    """FastAPI dependency — validates the Bearer token and returns verified claims.

    When ``KEYCLOAK_ENABLED`` is ``false`` (env var), auth is bypassed and a
    dummy ``TokenClaims`` is returned for local development.

    Steps:
    1. Extract the raw token string from the ``Authorization: Bearer`` header.
    2. Call ``validate_token()`` to verify signature, audience, issuer, and expiry.
    3. Resolve ``realm_id`` and ``user_id`` from the decoded claims.
    4. Call ``check_decision()`` for the role-based policy gate.
    5. Return ``TokenClaims`` including the raw ``token_str`` for OBO exchange.

    Raises:
        HTTPException 401: Missing, malformed, expired, wrong-audience, or invalid JWT.
        HTTPException 403: Role check denies the request.
        HTTPException 400: ``realm_id`` or ``user_id`` cannot be resolved from claims.
    """
    # ── Mode 1: API-key bypass ──────────────────────────────────────────────
    # If the request carries x-api-key and it matches a configured key, grant
    # access immediately — no Bearer token or Keycloak round-trip needed.
    # This covers VS Code extension / code-server deployments that use static
    # API-key auth and send no Authorization header.
    _api_key = request.headers.get("x-api-key", "").strip()
    if _api_key:
        if _api_key in _VALID_API_KEYS:
            logger.info("[AUTH] API-key auth accepted (key=%.4s…)", _api_key)
            return TokenClaims(
                realm_id="apikey",
                user_id=f"apikey:{_api_key}",
                token_str="",
                raw={"auth_method": "api_key"},
            )
        logger.warning("[AUTH] API-key rejected (key=%.4s…)", _api_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    # ── Mode 2: Keycloak disabled (local dev) ───────────────────────────────
    if not KEYCLOAK_ENABLED:
        logger.warning(
            "[AUTH] Keycloak authentication is DISABLED (KEYCLOAK_ENABLED=false). "
            "Do NOT use this in production."
        )
        return TokenClaims(
            realm_id="local",
            user_id="local-dev-user",
            token_str="",
            raw={},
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
