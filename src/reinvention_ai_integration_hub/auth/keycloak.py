"""
Keycloak utilities for Integration Hub.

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
                          Default: canvas-web-core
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

import logging
import os
from uuid import uuid4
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

# Hub's own service client — fallback used for token exchange when no azp-specific entry is found
CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "canvas-backend-core")
CLIENT_SECRET: str = os.getenv("KEYCLOAK_CLIENT_SECRET", "")


def _get_client_credentials(azp: str) -> tuple[str, str]:
    """Resolve (client_id, client_secret) for the given *azp* claim.

    Looks for ``{PREFIX}_KEYCLOAK_CLIENT_ID`` / ``{PREFIX}_KEYCLOAK_CLIENT_SECRET``
    env vars where PREFIX is the ``azp`` value with hyphens replaced by underscores
    and converted to uppercase.  Falls back to ``KEYCLOAK_CLIENT_ID`` /
    ``KEYCLOAK_CLIENT_SECRET`` when no azp-specific vars are set.

    Example::

        azp = 'canvas-backend-core'
        prefix = 'CANVAS_BACKEND_CORE'
        # looks for CANVAS_BACKEND_CORE_KEYCLOAK_CLIENT_ID and
        # CANVAS_BACKEND_CORE_KEYCLOAK_CLIENT_SECRET
    """
    prefix = azp.replace("-", "_").upper()
    return (
        os.getenv(f"{prefix}_KEYCLOAK_CLIENT_ID") or CLIENT_ID,
        os.getenv(f"{prefix}_KEYCLOAK_CLIENT_SECRET") or CLIENT_SECRET,
    )

# Comma-separated list of downstream service client IDs that IH is allowed to exchange tokens for.
# e.g. TOKEN_EXCHANGE_AUDIENCES=ent-mem-backend-core,tools-backend-core
TOKEN_EXCHANGE_AUDIENCES: set[str] = {
    a.strip()
    for a in os.getenv(
        "TOKEN_EXCHANGE_AUDIENCES", "enterprise-memory-backend-core"
    ).split(",")
    if a.strip()
}
DECISION_API_URL: str = os.getenv("DECISION_API_URL", "")
DECISION_API_ENABLED: bool = (
    os.getenv("DECISION_API_ENABLED", "true").strip().lower() == "true"
)

ISSUER: str = f"{KEYCLOAK_URL}/realms/{REALM}"
JWKS_URL: str = f"{ISSUER}/protocol/openid-connect/certs"
TOKEN_ENDPOINT: str = f"{ISSUER}/protocol/openid-connect/token"
ALGORITHMS: list[str] = ["RS256"]

# Accept issuer with or without a trailing slash (Keycloak sometimes adds one)
_VALID_ISSUERS: tuple[str, str] = (ISSUER.rstrip("/"), ISSUER.rstrip("/") + "/")


# ── FUNCTION 1: Token Validation ───────────────────────────────────────────────


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """Fetch and cache the JWKS (public keys) from Keycloak.

    The result is cached for the lifetime of the process.
    Call ``_get_jwks.cache_clear()`` to force a refresh after a key rotation.
    """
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
    """Validate a Keycloak JWT access token issued by canvas-web-core for Integration Hub.

    Verifies:
    - Token format (three dot-separated Base64 segments)
    - Audience must contain ``canvas-web-core`` (KEYCLOAK_TOKEN_AUDIENCE)
    - RS256 signature against Keycloak JWKS public keys
    - Expiry (``exp``) with a 10-second clock-skew leeway
    - Issuer (``iss``) against the configured realm URL

    Args:
        access_token: Raw JWT string from the ``Authorization: Bearer`` header.

    Returns:
        Decoded payload dict on success.

    Raises:
        ValueError: With a human-readable message on any validation failure.
    """
    if not access_token or not access_token.strip():
        raise ValueError("Access token is required")

    if access_token.strip().count(".") != 2:
        raise ValueError("Invalid token format: expected three dot-separated segments")

    logger.debug(
        "validate_token: reading unverified claims to inspect audience before full decode..."
    )
    try:
        unverified = jwt.decode(
            access_token, algorithms=ALGORITHMS, options={"verify_signature": False}
        )
    except jwt.exceptions.DecodeError as exc:
        logger.error("Failed to read unverified claims: %s", exc)
        raise ValueError("Malformed token") from exc

    logger.debug(
        "validate_token: checking audience claim — expected: '%s'", TOKEN_AUDIENCE
    )
    raw_aud = unverified.get("aud")
    if raw_aud is None:
        raise ValueError("Token missing audience claim")
    aud_list = [raw_aud] if isinstance(raw_aud, str) else list(raw_aud)
    if TOKEN_AUDIENCE not in aud_list:
        logger.warning(
            "Audience mismatch — expected '%s', got: %s", TOKEN_AUDIENCE, raw_aud
        )
        raise ValueError(
            f"Invalid audience: expected '{TOKEN_AUDIENCE}', got {raw_aud!r}"
        )

    logger.debug(
        "validate_token: audience OK (%s). Resolving RS256 signing key from Keycloak JWKS...",
        TOKEN_AUDIENCE,
    )
    try:
        signing_key = _get_signing_key(access_token)
    except requests.RequestException as exc:
        logger.error("JWKS fetch error during token validation: %s", exc)
        raise ValueError("Authentication service unavailable") from exc

    logger.debug(
        "validate_token: signing key resolved. Performing full RS256 decode..."
    )
    try:
        payload = jwt.decode(
            access_token,
            signing_key,
            algorithms=ALGORITHMS,
            audience=TOKEN_AUDIENCE,
            leeway=10,  # 10-second clock-skew leeway (standard)
            options={"verify_iss": False},
        )
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        raise ValueError("Access token has expired") from None
    except jwt.exceptions.InvalidTokenError as exc:
        logger.error("JWT decode error: %s", exc)
        raise ValueError(f"Invalid access token: {exc!s}") from exc

    # Manual issuer check — tolerates trailing-slash variants
    token_iss = (payload.get("iss") or "").rstrip("/")
    if token_iss not in _VALID_ISSUERS:
        raise ValueError(f"Issuer not allowed: {payload.get('iss')!r}")

    logger.info(
        "Token validated — sub: %s, azp: %s",
        payload.get("sub"),
        payload.get("azp"),
    )
    return payload


# ── FUNCTION 2: Token Exchange (OBO) ──────────────────────────────────────────


def exchange_token(subject_token: str, audience: str) -> str:
    """Exchange a received access token for one scoped to a target service.

    Integration Hub uses its own ``hub-backend-core`` client credentials to perform
    an OAuth 2.0 Token Exchange (RFC 8693 / OBO) when calling downstream services
    such as Enterprise Memory.

    How it works:
    - IH sends the token it *received* from Canvas as ``subject_token``.
    - Keycloak issues a *new* token whose audience is the target service.
    - The original user identity (``sub``) is preserved in the new token.

    The ``audience`` must be one of the values configured in ``TOKEN_EXCHANGE_AUDIENCES``.

    Args:
        subject_token: The JWT token that IH received from its caller (Canvas).
        audience:      Target service client ID (e.g. ``enterprise-memory-backend-core``).

    Returns:
        New access token string scoped for *audience*.

    Raises:
        ValueError:               If audience is not in the allowed list, or if
                                  ``KEYCLOAK_CLIENT_SECRET`` is not configured.
        requests.RequestException: On network or Keycloak errors.
    """
    # Extract azp from the subject token (unverified — token already validated upstream)
    try:
        _unverified = jwt.decode(
            subject_token, algorithms=ALGORITHMS, options={"verify_signature": False}
        )
        _azp = _unverified.get("azp", "")
    except Exception:
        _azp = ""
    client_id, client_secret = _get_client_credentials(_azp)

    if not client_secret:
        raise ValueError(
            f"No client secret found for azp '{_azp}'. "
            f"Set {_azp.replace('-', '_').upper()}_KEYCLOAK_CLIENT_SECRET "
            "or KEYCLOAK_CLIENT_SECRET."
        )

    if audience not in TOKEN_EXCHANGE_AUDIENCES:
        raise ValueError(
            f"Audience '{audience}' is not in the allowed TOKEN_EXCHANGE_AUDIENCES list. "
            f"Allowed: {sorted(TOKEN_EXCHANGE_AUDIENCES)}"
        )

    logger.info(
        "exchange_token: initiating OBO token exchange — "
        "azp: %s, client: %s → target audience: %s, endpoint: %s",
        _azp,
        client_id,
        audience,
        TOKEN_ENDPOINT,
    )

    data = {
        "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
        "client_id": client_id,
        "client_secret": client_secret,
        "subject_token": subject_token,
        "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "audience": audience,
    }

    verify_ssl = os.getenv("KEYCLOAK_VERIFY_SSL", "true").lower() != "false"
    try:
        logger.debug(
            "exchange_token: sending token-exchange POST to Keycloak "
            "(requested audience: %s)...",
            audience,
        )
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
            raise requests.RequestException(
                "Token exchange response missing access_token"
            )

        logger.info(
            "Token exchange successful — azp: %s, client: %s → audience: %s",
            _azp,
            client_id,
            audience,
        )
        return new_token

    except requests.exceptions.Timeout:
        logger.error("Timeout during token exchange to audience '%s'", audience)
        raise requests.RequestException("Token exchange timeout") from None

    except requests.exceptions.ConnectionError:
        logger.error(
            "Connection error during token exchange to audience '%s'", audience
        )
        raise requests.RequestException(
            "Cannot connect to Keycloak for token exchange"
        ) from None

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


# ── Shared helper: resolve EM token ────────────────────────────────────────────


def resolve_em_token(
    subject_token: str | None = None,
    audience: str = "enterprise-memory-backend-core",
) -> str | None:
    """Resolve a Bearer token for Enterprise Memory API calls.

    Resolution order:
      1. If *subject_token* is provided **and** Keycloak is enabled → OBO exchange.
      2. If Keycloak is **disabled** and ``EM_STATIC_TOKEN`` env var is set → static token.
      3. Otherwise → ``None`` (no auth header will be sent).

    This is the single entry-point that both Context Builder and
    Document Retrieval services should call so the logic stays in one place.
    """
    if subject_token and KEYCLOAK_ENABLED:
        try:
            token = exchange_token(subject_token, audience)
            logger.info(
                "resolve_em_token: OBO exchange successful for audience=%s", audience
            )
            return token
        except Exception as exc:
            logger.error("resolve_em_token: OBO exchange failed: %s", exc)
            return None

    static_token = os.getenv("EM_STATIC_TOKEN", "").strip()
    if not KEYCLOAK_ENABLED and static_token:
        logger.info("resolve_em_token: Keycloak disabled — using EM_STATIC_TOKEN")
        return static_token

    logger.debug(
        "resolve_em_token: no token available — EM calls will be unauthenticated"
    )
    return None


# ── FUNCTION 3: Decision API ───────────────────────────────────────────────────


def check_decision(
    token_claims: dict,
    resource: str,
    action: str,
    token_str: str = "",
    endpoint: str | None = None,
    method: str | None = None,
    mode: str | None = None,
    trace_id: str | None = None,
    request_id: str | None = None,
) -> bool:
    """Check whether the token holder is authorised to perform *action* on *resource*.

    Role-based rules (from ``resource_access.<client_id>.roles`` in the JWT):

    - ``ih_admin``    → **Allow**
    - ``ih_executor`` → **Allow**
    - anything else   → **Deny**

    When ``DECISION_API_URL`` is set, the function will delegate to the real
    Decision API (uncomment the block inside to activate).

    Args:
        token_claims: Decoded JWT payload from ``validate_token()``.
        resource:     The API resource being accessed (e.g. ``"integration-hub"``).
        action:       The HTTP method or operation (e.g. ``"access"``).

    Returns:
        ``True`` if the request is allowed, ``False`` if denied.
    """
    sub = token_claims.get("sub", "unknown")
    logger.info(
        "check_decision: evaluating access — sub: %s, resource: %s, action: %s",
        sub,
        resource,
        action,
    )

    if DECISION_API_ENABLED:
        if not DECISION_API_URL:
            logger.error(
                "DECISION_API_ENABLED=true but DECISION_API_URL is not set; denying access"
            )
            return False

        verify_ssl = os.getenv("KEYCLOAK_VERIFY_SSL", "true").lower() != "false"
        timeout_seconds = float(os.getenv("DECISION_API_TIMEOUT_SECONDS", "5"))
        trace_header = trace_id or str(uuid4())
        request_header = request_id or str(uuid4())
        endpoint_value = endpoint or "/"
        method_value = (method or "GET").upper()
        access_mode = (mode or "").strip().lower()
        decision_url = f"{DECISION_API_URL.rstrip('/')}/v1/policies/decide"

        try:
            response = requests.post(
                decision_url,
                json={
                    "data": {
                        "api": {
                            "uri": endpoint_value,
                            "verb": method_value,
                        },
                        "metadata": {
                            "agentMode": access_mode,
                        },
                        "resource": {
                            "name": resource,
                            "action": action,
                            "mode": access_mode,
                        },
                    }
                },
                headers={
                    "Authorization": f"Bearer {token_str}",
                    "Content-Type": "application/json",
                    "x-trace-id": trace_header,
                    "x-request-id": request_header,
                },
                timeout=timeout_seconds,
                verify=verify_ssl,
            )
            response.raise_for_status()
            decision_payload = response.json()
            normalized_payload = (
                decision_payload.get("result")
                if isinstance(decision_payload.get("result"), dict)
                else decision_payload
            )
            decision = str(normalized_payload.get("decision", "deny")).strip().lower()
            allowed = decision == "allow"
            logger.info(
                "Decision API response — sub: %s, decision: %s, endpoint: %s, method: %s",
                sub,
                decision,
                endpoint_value,
                method_value,
            )
            return allowed
        except Exception as exc:
            logger.error("Decision API error for sub=%s: %s", sub, exc)
            return False

    # ── Decision API disabled — bypass decision check ──────────────────────────
    logger.info(
        "check_decision: DECISION_API_ENABLED=false — access granted for sub: %s",
        sub,
    )
    return True
