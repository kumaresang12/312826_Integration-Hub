"""
Marketplace Auth (Execution Service)

Self-contained helper for resolving the authentication headers required to call a
marketplace-registered agent during execution.

When an agent was onboarded from the SynOps marketplace it carries a
``contribution_id`` and an ``auth_type`` in its ``marketplace_info``. The agent's
real credentials are NOT stored in the registry — they must be fetched fresh from
the Marketplace ``fetchSecretDetails`` GraphQL API at execution time using the
caller's bearer token (exchanged, on-behalf-of, for a marketplace-scoped token).

This module is intentionally standalone and duplicates the small amount of
Keycloak token-exchange plumbing it needs so the execution service does not depend
on the integration-hub onboarding code.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# ── Marketplace configuration ──────────────────────────────────────────────────

# Marketplace GraphQL API used to resolve agent secrets for authenticated calls.
MARKETPLACE_API_URL: str = os.getenv("MARKETPLACE_API_URL", "")

# Audience used when exchanging the caller token for a marketplace-scoped token.
MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE: str = os.getenv(
    "MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE", "marketplace-backend-core"
)

# ── Keycloak configuration (duplicated; standalone) ────────────────────────────

KEYCLOAK_ENABLED: bool = os.getenv("KEYCLOAK_ENABLED", "true").lower() != "false"
KEYCLOAK_URL: str = os.getenv(
    "KEYCLOAK_URL",
    "https://reinventionai-sandbox.accenture.com/keycloak",
)
KEYCLOAK_REALM: str = os.getenv("KEYCLOAK_REALM", "eng-sandbox1")
KEYCLOAK_CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "canvas-backend-core")
KEYCLOAK_CLIENT_SECRET: str = os.getenv("KEYCLOAK_CLIENT_SECRET", "")
KEYCLOAK_VERIFY_SSL: bool = os.getenv("KEYCLOAK_VERIFY_SSL", "true").lower() != "false"

_TOKEN_ENDPOINT: str = (
    f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/token"
)

# Matches a canonical UUID (used as the contributionId).
_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

# ── Resolved-token cache (keyed by contribution_id) ────────────────────────────

# Default token TTL: 50 minutes (most OAuth/OBO tokens expire at 60 min).
_DEFAULT_TOKEN_TTL_SECONDS = 3000

# contribution_id -> (token, fetched_at_epoch_seconds)
_token_cache: dict[str, tuple[str, float]] = {}
_cache_lock = asyncio.Lock()


def map_auth_type(auth_type: str) -> str:
    """Map a marketplace authType to a runtime auth-type identifier."""
    normalized = (auth_type or "").strip().lower()
    mapping = {
        "oauth": "jwt",
        "oauth2": "jwt",
        "bearertoken": "jwt",
        "bearer_token": "jwt",
        "bearer": "jwt",
        "jwt": "jwt",
        "apikey": "api_key",
        "api_key": "api_key",
    }
    return mapping.get(normalized, normalized or "none")


def _exchange_token(subject_token: str, audience: str) -> str:
    """Exchange the caller token for a token scoped to ``audience`` (RFC 8693 / OBO).

    Duplicated from the integration-hub auth layer so the execution service stays
    self-contained. Uses the service client credentials configured via the
    ``KEYCLOAK_*`` environment variables.
    """
    if not KEYCLOAK_CLIENT_SECRET:
        raise ValueError(
            "KEYCLOAK_CLIENT_SECRET is not set; cannot perform token exchange."
        )

    data = {
        "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
        "client_id": KEYCLOAK_CLIENT_ID,
        "client_secret": KEYCLOAK_CLIENT_SECRET,
        "subject_token": subject_token,
        "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "audience": audience,
    }

    response = httpx.post(
        _TOKEN_ENDPOINT,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=data,
        timeout=15.0,
        verify=KEYCLOAK_VERIFY_SSL,
    )
    response.raise_for_status()

    new_token = response.json().get("access_token", "")
    if not new_token:
        raise ValueError("Token exchange response missing access_token.")
    return new_token


async def get_marketplace_access_token(subject_token: str) -> str:
    """Exchange the caller token for a marketplace-scoped access token."""
    if not subject_token:
        raise ValueError(
            "Cannot fetch marketplace secret: caller access token is missing."
        )

    loop = asyncio.get_event_loop()
    token = await loop.run_in_executor(
        None,
        lambda: _exchange_token(subject_token, MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE),
    )
    if not token:
        raise ValueError("Marketplace token exchange returned an empty token.")
    return token


async def fetch_secret_details(
    contribution_id: str, subject_token: str
) -> dict[str, Any]:
    """Fetch the agent's secret details from the Marketplace GraphQL API.

    Returns the parsed secret dict. The shape depends on the auth type:
      - JWT / Bearer Token / API Key -> {"token": "..."}
      - OAuth -> {"client_id", "client_secret", "token_endpoint", "client_scope"}
    """
    if not MARKETPLACE_API_URL:
        raise ValueError(
            "MARKETPLACE_API_URL is not configured; cannot fetch agent secret."
        )

    if not _UUID_RE.match(contribution_id or ""):
        raise ValueError(
            "contributionId must be a valid UUID to fetch secret details."
        )

    access_token = await get_marketplace_access_token(subject_token)

    # contribution_id is validated as a UUID above, safe to inline.
    query = (
        "query FetchSecretDetails { fetchSecretDetails(contributionId: "
        f'"{contribution_id}") {{ success message data }} }}'
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            MARKETPLACE_API_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
            },
            json={"query": query},
        )
    response.raise_for_status()

    body = response.json()
    if body.get("errors"):
        raise ValueError(
            f"Marketplace secret API returned errors: {body['errors']}"
        )

    node = (body.get("data") or {}).get("fetchSecretDetails") or {}
    if not node.get("success"):
        raise ValueError(
            f"fetchSecretDetails failed: {node.get('message', 'unknown error')}"
        )

    data_str = node.get("data")
    if isinstance(data_str, str):
        secret = json.loads(data_str)
    elif isinstance(data_str, dict):
        secret = data_str
    else:
        raise ValueError("fetchSecretDetails returned no secret data.")
    return secret


async def fetch_oauth_token_inline(secret: dict[str, Any]) -> str:
    """Acquire an OAuth access token via client_credentials using secret details."""
    token_endpoint = secret.get("token_endpoint", "")
    client_id = secret.get("client_id", "")
    client_secret = secret.get("client_secret", "")
    scope = secret.get("client_scope") or secret.get("scope") or ""

    if not all([token_endpoint, client_id, client_secret]):
        raise ValueError(
            "OAuth secret is missing token_endpoint/client_id/client_secret."
        )

    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    if scope:
        data["scope"] = scope

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.post(
                token_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.TimeoutException as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} timed out. "
                "Check that the token_endpoint in the Marketplace secret is reachable."
            ) from exc
        except httpx.ConnectError as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} failed — "
                f"connection error: {exc}. "
                "Check that the token_endpoint in the Marketplace secret is correct "
                "and reachable from this environment."
            ) from exc
        except httpx.RequestError as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} failed — "
                f"{type(exc).__name__}: {exc}."
            ) from exc

    if response.status_code >= 400:
        error_detail = ""
        try:
            err_body = response.json()
            error_detail = err_body.get("error_description") or err_body.get("error") or ""
        except Exception:
            error_detail = response.text[:200] if response.text else ""
        raise ValueError(
            f"OAuth client-credentials exchange failed "
            f"(HTTP {response.status_code}) for token_endpoint {token_endpoint}"
            + (f": {error_detail}" if error_detail else ".")
            + " Verify the client_id and client_secret stored in the Marketplace secret."
        )

    try:
        token = response.json().get("access_token", "")
    except Exception as exc:
        raise ValueError(
            f"OAuth client-credentials response from {token_endpoint} is not valid "
            f"JSON: {exc}."
        ) from exc

    if not token:
        raise ValueError("OAuth token response did not contain an access_token.")
    return token


async def resolve_agent_auth_token(
    auth_type: str, contribution_id: str, subject_token: str
) -> str:
    """Resolve the bearer/api-key token used to call a marketplace agent.

    Fetches the secret from the Marketplace API and, for OAuth, performs an
    additional client_credentials exchange against the returned token endpoint.
    """
    secret = await fetch_secret_details(contribution_id, subject_token)
    normalized = (auth_type or "").strip().lower()

    if normalized in ("oauth", "oauth2"):
        return await fetch_oauth_token_inline(secret)

    # JWT / Bearer Token / API Key all map to a direct token.
    token = secret.get("token", "")
    if not token:
        raise ValueError(
            f"Marketplace secret for authType '{auth_type}' did not contain a token."
        )
    return token


async def _get_cached_token(
    auth_type: str, contribution_id: str, subject_token: str
) -> str:
    """Return a cached resolved token or fetch and cache a fresh one."""
    now = time.time()

    cached = _token_cache.get(contribution_id)
    if cached and (now - cached[1]) < _DEFAULT_TOKEN_TTL_SECONDS:
        return cached[0]

    async with _cache_lock:
        # Double-check after acquiring the lock.
        cached = _token_cache.get(contribution_id)
        if cached and (time.time() - cached[1]) < _DEFAULT_TOKEN_TTL_SECONDS:
            return cached[0]

        token = await resolve_agent_auth_token(
            auth_type, contribution_id, subject_token
        )
        _token_cache[contribution_id] = (token, time.time())
        return token


async def resolve_marketplace_auth_headers(
    marketplace_info: dict[str, Any], subject_token: str
) -> dict[str, str]:
    """Resolve the auth headers to apply to an outbound marketplace-agent call.

    Returns an empty dict when the agent is not a marketplace agent or has no
    auth requirement. Raises on any failure so the step can fail with a clear
    authentication error.
    """
    marketplace_info = marketplace_info or {}
    contribution_id = marketplace_info.get("contribution_id", "")
    auth_type = marketplace_info.get("auth_type", "")

    # Not a marketplace agent, or no auth required.
    if not contribution_id or map_auth_type(auth_type) == "none":
        return {}

    if not subject_token:
        raise ValueError(
            "Caller token is required to resolve marketplace agent credentials "
            f"for contribution_id '{contribution_id}'."
        )

    token = await _get_cached_token(auth_type, contribution_id, subject_token)

    if map_auth_type(auth_type) == "api_key":
        # API keys are sent verbatim (no Bearer prefix).
        return {"Authorization": token}
    return {"Authorization": f"Bearer {token}"}
