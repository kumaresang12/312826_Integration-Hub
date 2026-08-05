"""
Marketplace Auth (Execution Service)

Self-contained helper for resolving the authentication headers required to call a
marketplace-registered agent during execution.

When an agent was onboarded from the SynOps marketplace it may carry a
``contribution_id`` in registry **metadata** (reference only). Auth **type**
is read from ``runtime.http_config.auth``. When runtime auth has a type but no
inline credentials, secrets are fetched from the Marketplace
``fetchSecretDetails`` GraphQL API at execution time using the caller's bearer
token (exchanged, on-behalf-of, for a marketplace-scoped token).

``marketplace_info`` is not used for execution — it is view/reference only.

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
import jwt

logger = logging.getLogger(__name__)

# ── Marketplace configuration ──────────────────────────────────────────────────

# Marketplace GraphQL API used to resolve agent secrets for authenticated calls.
MARKETPLACE_API_URL: str = os.getenv("MARKETPLACE_API_URL", "")
MARKETPLACE_API_TIMEOUT: float = float(
    os.getenv("MARKETPLACE_API_TIMEOUT", "30")
)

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


def _get_client_credentials(azp: str) -> tuple[str, str]:
    """Resolve (client_id, client_secret) for the given *azp* claim.

    Looks for ``{PREFIX}_KEYCLOAK_CLIENT_ID`` / ``{PREFIX}_KEYCLOAK_CLIENT_SECRET``
    env vars where PREFIX is the ``azp`` value with hyphens replaced by underscores
    and converted to uppercase.  Falls back to ``KEYCLOAK_CLIENT_ID`` /
    ``KEYCLOAK_CLIENT_SECRET`` when no azp-specific vars are set.
    """
    prefix = azp.replace("-", "_").upper()
    return (
        os.getenv(f"{prefix}_KEYCLOAK_CLIENT_ID") or KEYCLOAK_CLIENT_ID,
        os.getenv(f"{prefix}_KEYCLOAK_CLIENT_SECRET") or KEYCLOAK_CLIENT_SECRET,
    )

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
    """Normalize marketplace authType for runtime classification.

    Keeps ``oauth`` / ``oauth2`` as declared in the marketplace template.
    Align with ``manifest_transformer._map_auth_type`` in integration-hub.
    """
    normalized = (auth_type or "").strip().lower()
    aliases = {
        "bearertoken": "jwt",
        "bearer_token": "jwt",
        "bearer": "jwt",
        "apikey": "api_key",
        # Azure AI Foundry (Entra ID)
        "azure": "azure_ad",
        "azure_ai_foundry": "azure_ad",
        "entra": "azure_ad",
        "entra_id": "azure_ad",
        # Vertex AI / GCP service account
        "gcp": "gcp_service_account",
        "vertex_ai": "gcp_service_account",
        "vertexai": "gcp_service_account",
        "google_service_account": "gcp_service_account",
        # AWS Bedrock AgentCore (SigV4)
        "aws_sigv4": "sigv4",
        "aws_iam": "sigv4",
        "iam": "sigv4",
    }
    return aliases.get(normalized, normalized or "none")


def requires_marketplace_credentials(auth_type: str) -> bool:
    """Return True when execution must fetch credentials from Marketplace secrets."""
    return map_auth_type(auth_type) not in ("", "none")


def get_contribution_id_from_metadata(agent_metadata: dict[str, Any] | None) -> str:
    """Read contribution_id from registry metadata (reference only, not marketplace_info)."""
    meta = agent_metadata or {}
    return str(
        meta.get("contribution_id") or meta.get("contributionId") or ""
    ).strip()


def has_inline_auth_credentials(auth_config: dict[str, Any] | None) -> bool:
    """Return True when runtime auth already carries usable credentials."""
    if not auth_config:
        return False

    auth_type = map_auth_type(str(auth_config.get("type", "")))
    if auth_type == "none":
        return False

    if auth_config.get("token") or auth_config.get("api_key"):
        return True

    if auth_type in ("jwt", "oauth", "oauth2"):
        return bool(
            auth_config.get("token_endpoint")
            and auth_config.get("client_id")
            and auth_config.get("client_secret")
        )

    if auth_type == "username_password":
        return bool(
            auth_config.get("token_url")
            and auth_config.get("username")
            and auth_config.get("password")
        )

    if auth_type == "api_key":
        return bool(auth_config.get("token") or auth_config.get("api_key"))

    if auth_type == "azure_ad":
        return bool(
            auth_config.get("tenant_id")
            and auth_config.get("client_id")
            and auth_config.get("client_secret")
        )

    if auth_type == "gcp_service_account":
        return bool(
            auth_config.get("service_account_info")
            or auth_config.get("service_account_json")
        )

    if auth_type == "sigv4":
        return bool(
            (
                auth_config.get("access_key_id")
                or auth_config.get("aws_access_key_id")
            )
            and (
                auth_config.get("secret_access_key")
                or auth_config.get("aws_secret_access_key")
            )
            and (auth_config.get("region") or auth_config.get("aws_region"))
        )

    return False


def _exchange_token(subject_token: str, audience: str) -> str:
    """Exchange the caller token for a token scoped to ``audience`` (RFC 8693 / OBO).

    Duplicated from the integration-hub auth layer so the execution service stays
    self-contained. Uses the service client credentials configured via the
    ``KEYCLOAK_*`` environment variables.
    """
    # Extract azp from the subject token (unverified — token is already validated upstream)
    try:
        _unverified = jwt.decode(
            subject_token, algorithms=["RS256"], options={"verify_signature": False}
        )
        _azp = _unverified.get("azp", "")
    except Exception:
        _azp = ""
    _client_id, _client_secret = _get_client_credentials(_azp)

    if not _client_secret:
        raise ValueError(
            f"No client secret found for azp '{_azp}'. "
            f"Set {_azp.replace('-', '_').upper()}_KEYCLOAK_CLIENT_SECRET "
            "or KEYCLOAK_CLIENT_SECRET."
        )

    data = {
        "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
        "client_id": _client_id,
        "client_secret": _client_secret,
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

    async with httpx.AsyncClient(timeout=MARKETPLACE_API_TIMEOUT) as client:
        try:
            response = await client.post(
                MARKETPLACE_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}",
                },
                json={"query": query},
            )
        except httpx.TimeoutException as exc:
            raise ValueError(
                f"Marketplace fetchSecretDetails timed out after "
                f"{MARKETPLACE_API_TIMEOUT}s for contribution_id={contribution_id}. "
                "Check MARKETPLACE_API_URL connectivity or increase "
                "MARKETPLACE_API_TIMEOUT."
            ) from exc
        except httpx.RequestError as exc:
            raise ValueError(
                f"Marketplace fetchSecretDetails request failed for "
                f"contribution_id={contribution_id}: {exc}"
            ) from exc

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ValueError(
            f"Marketplace fetchSecretDetails failed with status "
            f"{exc.response.status_code}: {exc.response.text[:500]}"
        ) from exc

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


def _headers_from_static_token(auth_config: dict[str, Any]) -> dict[str, str]:
    token = str(auth_config["token"])
    header_name = auth_config.get("header_name", "Authorization")
    if map_auth_type(str(auth_config.get("type", ""))) == "api_key":
        return {header_name: token}
    prefix = auth_config.get("prefix", "Bearer")
    header_value = f"{prefix} {token}" if prefix else token
    return {header_name: header_value}


def _get_auth_provider():
    try:
        from .agent_auth_provider import get_auth_provider
    except ImportError:
        from execution_service.executor.agent_auth_provider import get_auth_provider
    return get_auth_provider()


async def _resolve_inline_auth_headers(auth_config: dict[str, Any]) -> dict[str, str]:
    if auth_config.get("token"):
        return _headers_from_static_token(auth_config)
    provider = _get_auth_provider()
    return await provider.resolve_auth_headers(auth_config)


async def resolve_agent_auth_headers(
    runtime: dict[str, Any] | None,
    agent_metadata: dict[str, Any] | None,
    subject_token: str,
) -> dict[str, str]:
    """Resolve auth headers for an agent call from registry runtime config.

    Decision order:
      1. Read ``auth.type`` from ``runtime.http_config.auth``.
      2. If auth type is ``none`` / empty → no auth headers.
      3. If runtime auth includes inline credentials → use them directly
         (no Marketplace secret fetch).
      4. If auth type is set but credentials are missing and
         ``metadata.contribution_id`` is present → fetch from Marketplace
         ``fetchSecretDetails`` using the caller OBO token.
      5. Otherwise (legacy non-marketplace agents) → attempt inline provider
         resolution only; return empty if credentials are unavailable.
    """
    http_config = (runtime or {}).get("http_config") or {}
    auth_cfg = http_config.get("auth") or {}
    auth_type = str(auth_cfg.get("type", "") or "")

    if not requires_marketplace_credentials(auth_type):
        return {}

    if has_inline_auth_credentials(auth_cfg):
        return await _resolve_inline_auth_headers(auth_cfg)

    contribution_id = get_contribution_id_from_metadata(agent_metadata)
    if not contribution_id:
        return {}

    if not subject_token:
        raise ValueError(
            "Caller token is required to resolve marketplace agent credentials "
            f"for contribution_id '{contribution_id}'."
        )

    token = await _get_cached_token(auth_type, contribution_id, subject_token)

    if map_auth_type(auth_type) == "api_key":
        return {"Authorization": token}
    return {"Authorization": f"Bearer {token}"}


async def resolve_marketplace_auth_headers(
    marketplace_info: dict[str, Any], subject_token: str
) -> dict[str, str]:
    """Deprecated: use ``resolve_agent_auth_headers`` with runtime + metadata."""
    auth_type = (
        marketplace_info.get("auth_type")
        or marketplace_info.get("authType")
        or ""
    )
    runtime = {"http_config": {"auth": {"type": auth_type}}}
    metadata = {
        "contribution_id": (
            marketplace_info.get("contribution_id")
            or marketplace_info.get("contributionId")
            or ""
        )
    }
    return await resolve_agent_auth_headers(runtime, metadata, subject_token)
