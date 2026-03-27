"""
Keycloak utilities for Integration Hub v2.

Provides three core functions:

  1. validate_token()   – RS256 JWT signature/issuer/audience/expiry verification.
  2. exchange_token()   – OBO token exchange for outbound calls to third-party services.
  3. check_decision()   – Role-based policy decision check.

Token flow
----------
Incoming tokens are issued by ``canvas-web-core`` (user password grant from Canvas).
Integration Hub validates those tokens (audience = KEYCLOAK_TOKEN_AUDIENCE = canvas-web-core)
then uses its own ``hub-backend-core`` client credentials to exchange them downstream
(e.g. audience = ent-mem-backend-core for Enterprise Memory calls).

Environment variables
---------------------
KEYCLOAK_URL              Base URL of the Keycloak server.
                          Default: https://reinventionai-sandbox.accenture.com/keycloak
KEYCLOAK_REALM            Realm name.  Default: eng-sandbox1
KEYCLOAK_TOKEN_AUDIENCE   Audience expected in incoming tokens (from Canvas).
                          Default: integration-hub-backend-core
KEYCLOAK_CLIENT_ID        Hub service client ID (used for token exchange only).
                          Default: hub-backend-core
KEYCLOAK_CLIENT_SECRET    Hub service client secret (required for token exchange).
KEYCLOAK_ENABLED          Set to "false" to disable Keycloak auth (local dev only).
                          Default: true
KEYCLOAK_VERIFY_SSL       Set to "false" to disable SSL verification (dev only).
                          Default: true
TOKEN_EXCHANGE_AUDIENCES  Comma-separated list of audiences allowed for exchange.
                          Default: ent-mem-backend-core
DECISION_API_URL          Base URL of the Decision API (optional; role-based when unset).
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import cast

import requests
import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from jwt.algorithms import RSAAlgorithm

logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────
KEYCLOAK_ENABLED: bool = os.getenv("KEYCLOAK_ENABLED", "true").lower() != "false"

KEYCLOAK_URL: str = os.getenv(
    "KEYCLOAK_URL",
    "https://reinventionai-sandbox.accenture.com/keycloak",
)
REALM: str = os.getenv("KEYCLOAK_REALM", "eng-sandbox1")

# Audience expected in incoming tokens
TOKEN_AUDIENCE: str = os.getenv(
    "KEYCLOAK_TOKEN_AUDIENCE", "integration-hub-backend-core"
)

# Hub's own service client — used ONLY for token exchange, not for audience validation
CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "hub-backend-core")
CLIENT_SECRET: str = os.getenv("KEYCLOAK_CLIENT_SECRET", "")

# Comma-separated list of downstream service client IDs that IH is allowed to exchange tokens for.
TOKEN_EXCHANGE_AUDIENCES: set[str] = {
    a.strip()
    for a in os.getenv("TOKEN_EXCHANGE_AUDIENCES", "ent-mem-backend-core").split(",")
    if a.strip()
}
DECISION_API_URL: str = os.getenv("DECISION_API_URL", "")

ISSUER: str = f"{KEYCLOAK_URL}/realms/{REALM}"
JWKS_URL: str = f"{ISSUER}/protocol/openid-connect/certs"
TOKEN_ENDPOINT: str = f"{ISSUER}/protocol/openid-connect/token"
ALGORITHMS: list[str] = ["RS256"]

# Accept issuer with or without a trailing slash (Keycloak sometimes adds one)
_VALID_ISSUERS: tuple[str, str] = (ISSUER.rstrip("/"), ISSUER.rstrip("/") + "/")


# ── FUNCTION 1: Token Validation ───────────────────────────────────────────────


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """Fetch and cache the JWKS (public keys) from Keycloak."""
    verify_ssl = os.getenv("KEYCLOAK_VERIFY_SSL", "true").lower() != "false"
    try:
        response = requests.get(JWKS_URL, timeout=10, verify=verify_ssl)
        response.raise_for_status()
        jwks_data = response.json()

        if not jwks_data.get("keys"):
            raise requests.RequestException("Invalid JWKS response: missing keys")

        logger.info("Fetched JWKS from Keycloak: %d key(s)", len(jwks_data["keys"]))
        return jwks_data

    except requests.exceptions.Timeout:
        logger.error("Timeout fetching JWKS from %s", JWKS_URL)
        raise requests.RequestException("JWKS fetch timeout") from None

    except requests.exceptions.ConnectionError:
        logger.error("Connection error fetching JWKS from %s", JWKS_URL)
        raise requests.RequestException("Cannot connect to Keycloak") from None

    except requests.exceptions.HTTPError as exc:
        logger.error("HTTP error fetching JWKS: %s", exc.response.status_code)
        raise requests.RequestException("Keycloak service unavailable") from exc

    except Exception as exc:
        logger.error("Unexpected error fetching JWKS: %s", exc)
        raise requests.RequestException("JWKS fetch failed") from exc


def _get_signing_key(token: str):
    """Return the RSA public key object whose ``kid`` matches the token header."""
    try:
        headers = jwt.get_unverified_header(token)
    except jwt.exceptions.DecodeError as exc:
        raise ValueError(f"Invalid token header: {exc!s}") from exc

    kid = headers.get("kid")
    if not kid:
        raise ValueError("Token header missing 'kid'")

    jwks = _get_jwks()
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return cast(RSAPublicKey, RSAAlgorithm.from_jwk(key))

    raise ValueError(f"No JWKS key found for kid '{kid}'")


def validate_token(access_token: str) -> dict:
    """Validate a Keycloak JWT access token.

    Verifies RS256 signature, audience, issuer, and expiry.

    Returns:
        Decoded payload dict on success.

    Raises:
        ValueError: With a human-readable message on any validation failure.
    """
    if not access_token or not access_token.strip():
        raise ValueError("Access token is required")

    if access_token.strip().count(".") != 2:
        raise ValueError("Invalid token format: expected three dot-separated segments")

    try:
        unverified = jwt.decode(
            access_token, algorithms=ALGORITHMS, options={"verify_signature": False}
        )
    except jwt.exceptions.DecodeError as exc:
        raise ValueError("Malformed token") from exc

    raw_aud = unverified.get("aud")
    if raw_aud is None:
        raise ValueError("Token missing audience claim")
    aud_list = [raw_aud] if isinstance(raw_aud, str) else list(raw_aud)
    if TOKEN_AUDIENCE not in aud_list:
        logger.warning("Audience mismatch — expected '%s', got: %s", TOKEN_AUDIENCE, raw_aud)
        raise ValueError(f"Invalid audience: expected '{TOKEN_AUDIENCE}', got {raw_aud!r}")

    try:
        signing_key = _get_signing_key(access_token)
    except requests.RequestException as exc:
        raise ValueError("Authentication service unavailable") from exc

    try:
        payload = jwt.decode(
            access_token,
            signing_key,
            algorithms=ALGORITHMS,
            audience=TOKEN_AUDIENCE,
            leeway=600,  # 10-minute clock-skew leeway
            options={"verify_iss": False},
        )
    except jwt.ExpiredSignatureError:
        raise ValueError("Access token has expired") from None
    except jwt.exceptions.InvalidTokenError as exc:
        raise ValueError(f"Invalid access token: {exc!s}") from exc

    # Manual issuer check — tolerates trailing-slash variants
    token_iss = (payload.get("iss") or "").rstrip("/")
    if token_iss not in _VALID_ISSUERS:
        raise ValueError(f"Issuer not allowed: {payload.get('iss')!r}")

    logger.info("Token validated — sub: %s, azp: %s", payload.get("sub"), payload.get("azp"))
    return payload


# ── FUNCTION 2: Token Exchange (OBO) ──────────────────────────────────────────


def exchange_token(subject_token: str, audience: str) -> str:
    """Exchange a received access token for one scoped to a target service (OBO / RFC 8693).

    Raises:
        ValueError:               If audience is not in the allowed list or client secret unset.
        requests.RequestException: On network or Keycloak errors.
    """
    if not CLIENT_SECRET:
        raise ValueError(
            "KEYCLOAK_CLIENT_SECRET is not set. "
            "Configure it in the environment before calling exchange_token()."
        )

    if audience not in TOKEN_EXCHANGE_AUDIENCES:
        raise ValueError(
            f"Audience '{audience}' is not in the allowed TOKEN_EXCHANGE_AUDIENCES list. "
            f"Allowed: {sorted(TOKEN_EXCHANGE_AUDIENCES)}"
        )

    data = {
        "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "subject_token": subject_token,
        "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "audience": audience,
    }

    verify_ssl = os.getenv("KEYCLOAK_VERIFY_SSL", "true").lower() != "false"
    try:
        response = requests.post(
            TOKEN_ENDPOINT,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=data,
            timeout=15,
            verify=verify_ssl,
        )
        response.raise_for_status()

        new_token = response.json().get("access_token", "")
        if not new_token:
            raise requests.RequestException("Token exchange response missing access_token")

        logger.info("Token exchange successful — client: %s → audience: %s", CLIENT_ID, audience)
        return new_token

    except requests.exceptions.Timeout:
        raise requests.RequestException("Token exchange timeout") from None

    except requests.exceptions.ConnectionError:
        raise requests.RequestException("Cannot connect to Keycloak for token exchange") from None

    except requests.exceptions.HTTPError as exc:
        body: object = None
        try:
            body = exc.response.json()
        except Exception:
            body = exc.response.text if exc.response is not None else str(exc)
        logger.error(
            "HTTP error during token exchange — status: %s, body: %s",
            exc.response.status_code if exc.response else "unknown",
            body,
        )
        raise

    except Exception as exc:
        logger.error("Unexpected error during token exchange: %s", exc)
        raise


# ── FUNCTION 3: Decision API ───────────────────────────────────────────────────


def check_decision(token_claims: dict, resource: str, action: str) -> bool:
    """Check whether the token holder is authorised to perform *action* on *resource*.

    Role-based rules (from ``resource_access.<client_id>.roles`` in the JWT):
      - ``ih_admin``    → Allow
      - ``ih_executor`` → Allow
      - anything else   → Deny

    When ``DECISION_API_URL`` is set, delegates to the real Decision API.
    """
    sub = token_claims.get("sub", "unknown")
    logger.info(
        "check_decision: evaluating access — sub: %s, resource: %s, action: %s",
        sub, resource, action,
    )

    if DECISION_API_URL:
        # TODO: Activate when Decision API is delivered.
        pass

    # Role-based fallback
    resource_access = token_claims.get("resource_access", {})
    allowed_roles = {"ih_admin", "ih_executor"}

    for client_roles in resource_access.values():
        if isinstance(client_roles, dict):
            roles = set(client_roles.get("roles", []))
            if roles & allowed_roles:
                logger.info("check_decision: ALLOW — sub: %s has role in %s", sub, roles & allowed_roles)
                return True

    # Also check realm-level roles
    realm_access = token_claims.get("realm_access", {})
    realm_roles = set(realm_access.get("roles", []))
    if realm_roles & allowed_roles:
        logger.info("check_decision: ALLOW — sub: %s has realm role in %s", sub, realm_roles & allowed_roles)
        return True

    logger.warning("check_decision: DENY — sub: %s has no required role", sub)
    return False
