"""
Agent Auth Provider - Universal authentication handler for agent execution.

Supports multiple auth types across agent runtimes:
- jwt (OAuth2 client_credentials): POST to token_endpoint with client_id, client_secret, scope
- username_password: POST credentials to token_url, extract token from response
- api_key: Static key passed in header (no token acquisition needed)
- azure_ad (Azure AI Foundry): Entra ID client_credentials -> Bearer token header
- gcp_service_account (Vertex AI / GCP): service-account OAuth2 access token -> Bearer header
- sigv4 (AWS Bedrock AgentCore): AWS Signature V4 request signing (request-aware)
- none: No authentication

Auth types fall into two categories:
- Header-producing: token/key resolved up front and injected as a request header.
- Request-signing (``sigv4``): requires the full request (method, URL, body) and is
  applied at the call site via :meth:`sign_request`.  ``resolve_auth_headers`` returns
  an empty dict for signing types so the call site can sign instead.

Includes in-memory token caching with TTL-based refresh and per-key locking
to prevent thundering herd on concurrent requests.
"""

import asyncio
import hashlib
import json
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Default token TTL: 50 minutes (most OAuth tokens expire at 60 min)
DEFAULT_TOKEN_TTL_SECONDS = 3000

# Default Azure Entra ID scope for Azure AI Foundry endpoints.
DEFAULT_AZURE_SCOPE = "https://ai.azure.com/.default"

# Default GCP OAuth2 scope for Vertex AI / Google Cloud endpoints.
DEFAULT_GCP_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

# AWS SigV4 default service (Bedrock AgentCore).
DEFAULT_SIGV4_SERVICE = "bedrock-agentcore"


def normalize_auth_type(auth_type: str | None) -> str:
    """Normalize an auth ``type`` value to its canonical form.

    Recognizes provider-friendly aliases (e.g. ``azure_ai_foundry`` -> ``azure_ad``,
    ``vertex_ai`` -> ``gcp_service_account``, ``aws_sigv4`` -> ``sigv4``).
    """
    normalized = (auth_type or "").strip().lower()
    aliases = {
        "oauth": "jwt",
        "oauth2": "jwt",
        "bearer": "jwt",
        "bearertoken": "jwt",
        "bearer_token": "jwt",
        "apikey": "api_key",
        # Azure AI Foundry
        "azure": "azure_ad",
        "azure_ai_foundry": "azure_ad",
        "entra": "azure_ad",
        "entra_id": "azure_ad",
        # Vertex AI / GCP
        "gcp": "gcp_service_account",
        "vertex_ai": "gcp_service_account",
        "vertexai": "gcp_service_account",
        "google_service_account": "gcp_service_account",
        # AWS SigV4 (Bedrock AgentCore)
        "aws_sigv4": "sigv4",
        "aws_iam": "sigv4",
        "iam": "sigv4",
    }
    return aliases.get(normalized, normalized or "none")


# Auth types that require request-aware signing rather than a pre-resolved header.
SIGNING_AUTH_TYPES = frozenset({"sigv4"})


def requires_request_signing(auth_config: dict[str, Any] | None) -> bool:
    """Return True when the auth config needs per-request signing (e.g. SigV4)."""
    if not auth_config:
        return False
    return normalize_auth_type(str(auth_config.get("type", ""))) in SIGNING_AUTH_TYPES


class AgentAuthProvider:
    """Singleton auth provider that acquires and caches tokens for agent calls."""

    _instance: "AgentAuthProvider | None" = None
    _lock = asyncio.Lock()

    _token_cache: dict[str, tuple[str, float]]
    _key_locks: dict[str, asyncio.Lock]

    def __new__(cls) -> "AgentAuthProvider":
        if cls._instance is None:
            instance = super().__new__(cls)
            instance._token_cache = {}
            instance._key_locks = {}
            cls._instance = instance
        return cls._instance

    def _cache_key(self, auth_config: dict[str, Any]) -> str:
        """Generate a unique cache key from the auth config identity fields."""
        auth_type = normalize_auth_type(str(auth_config.get("type", "")))
        if auth_type == "jwt":
            raw = f"jwt|{auth_config.get('token_endpoint', '')}|{auth_config.get('client_id', '')}"
        elif auth_type == "username_password":
            raw = f"pwd|{auth_config.get('token_url', '')}|{auth_config.get('username', '')}"
        elif auth_type == "azure_ad":
            raw = (
                f"azure|{auth_config.get('tenant_id', '')}|"
                f"{auth_config.get('client_id', '')}|"
                f"{auth_config.get('scope', DEFAULT_AZURE_SCOPE)}"
            )
        elif auth_type == "gcp_service_account":
            info = self._load_gcp_service_account_info(auth_config)
            raw = (
                f"gcp|{info.get('client_email', '') if info else ''}|"
                f"{info.get('project_id', '') if info else ''}|"
                f"{','.join(self._gcp_scopes(auth_config))}"
            )
        else:
            raw = f"{auth_type}|static"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    async def _get_key_lock(self, key: str) -> asyncio.Lock:
        """Get or create a per-key lock to prevent thundering herd."""
        async with AgentAuthProvider._lock:
            if key not in self._key_locks:
                self._key_locks[key] = asyncio.Lock()
            return self._key_locks[key]

    async def resolve_auth_headers(self, auth_config: dict[str, Any] | None) -> dict[str, str]:
        """
        Resolve authentication headers for an agent call.

        Args:
            auth_config: The auth configuration from runtime.http_config.auth

        Returns:
            Dict of headers to merge into the request (e.g. {"Authorization": "Bearer <token>"})
        """
        if not auth_config:
            return {}

        auth_type = normalize_auth_type(str(auth_config.get("type", "none")))

        if auth_type == "none":
            return {}

        # Request-signing auth types (e.g. SigV4) cannot be resolved as a static
        # header — the call site signs the full request via ``sign_request``.
        if auth_type in SIGNING_AUTH_TYPES:
            return {}

        if auth_config.get("token"):
            header_name = auth_config.get("header_name", "Authorization")
            prefix = auth_config.get("prefix", "Bearer")
            token = str(auth_config["token"])
            if auth_type == "api_key":
                return {header_name: token}
            header_value = f"{prefix} {token}" if prefix else token
            return {header_name: header_value}

        if auth_type == "jwt":
            return await self._resolve_jwt(auth_config)
        elif auth_type == "username_password":
            return await self._resolve_username_password(auth_config)
        elif auth_type == "api_key":
            return self._resolve_api_key(auth_config)
        elif auth_type == "azure_ad":
            return await self._resolve_azure_ad(auth_config)
        elif auth_type == "gcp_service_account":
            return await self._resolve_gcp_service_account(auth_config)
        else:
            return {}

    async def _resolve_jwt(self, auth_config: dict[str, Any]) -> dict[str, str]:
        """Acquire OAuth2 client_credentials token."""
        token_endpoint = auth_config.get("token_endpoint")
        client_id = auth_config.get("client_id")
        client_secret = auth_config.get("client_secret")
        scope = auth_config.get("scope", "")

        if not token_endpoint or not client_id or not client_secret:
            logger.warning(
                "JWT auth config missing required fields (token_endpoint, client_id, client_secret). "
                "Proceeding without token."
            )
            return {}

        key = self._cache_key(auth_config)
        ttl = auth_config.get("token_ttl_seconds", DEFAULT_TOKEN_TTL_SECONDS)

        # Check cache first (without lock for fast path)
        cached = self._token_cache.get(key)
        if cached and (time.time() - cached[1]) < ttl:
            token = cached[0]
        else:
            # Acquire per-key lock and fetch token
            key_lock = await self._get_key_lock(key)
            async with key_lock:
                # Double-check after acquiring lock
                cached = self._token_cache.get(key)
                if cached and (time.time() - cached[1]) < ttl:
                    token = cached[0]
                else:
                    token = await self._fetch_oauth2_token(
                        token_endpoint, client_id, client_secret, scope
                    )
                    if token:
                        self._token_cache[key] = (token, time.time())

        if not token:
            return {}

        header_name = auth_config.get("header_name", "Authorization")
        prefix = auth_config.get("prefix", "Bearer")
        header_value = f"{prefix} {token}" if prefix else token
        return {header_name: header_value}

    async def _resolve_username_password(self, auth_config: dict[str, Any]) -> dict[str, str]:
        """Acquire token via username/password POST."""
        token_url = auth_config.get("token_url")
        username = auth_config.get("username")
        password = auth_config.get("password")

        if not token_url or not username or not password:
            logger.warning(
                "Username/password auth config missing required fields (token_url, username, password). "
                "Proceeding without token."
            )
            return {}

        key = self._cache_key(auth_config)
        ttl = auth_config.get("token_ttl_seconds", DEFAULT_TOKEN_TTL_SECONDS)

        # Check cache first
        cached = self._token_cache.get(key)
        if cached and (time.time() - cached[1]) < ttl:
            token = cached[0]
        else:
            key_lock = await self._get_key_lock(key)
            async with key_lock:
                cached = self._token_cache.get(key)
                if cached and (time.time() - cached[1]) < ttl:
                    token = cached[0]
                else:
                    token = await self._fetch_password_token(
                        token_url, username, password, auth_config
                    )
                    if token:
                        self._token_cache[key] = (token, time.time())

        if not token:
            return {}

        header_name = auth_config.get("header_name", "Authorization")
        prefix = auth_config.get("prefix", "Bearer")
        header_value = f"{prefix} {token}" if prefix else token
        return {header_name: header_value}

    def _resolve_api_key(self, auth_config: dict[str, Any]) -> dict[str, str]:
        """Return static API key header."""
        api_key = auth_config.get("api_key", "")
        if not api_key:
            return {}
        header_name = auth_config.get("header_name", "X-API-KEY")
        return {header_name: api_key}

    async def _fetch_oauth2_token(
        self, token_endpoint: str, client_id: str, client_secret: str, scope: str
    ) -> str | None:
        """POST to OAuth2 token endpoint with client_credentials grant."""
        data = {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }
        if scope:
            data["scope"] = scope

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    token_endpoint,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )

            if response.status_code != 200:
                logger.error(
                    f"[AUTH] OAuth2 token request failed: status={response.status_code}, "
                    f"endpoint={token_endpoint}, body={response.text[:500]}"
                )
                return None

            token = response.json().get("access_token")
            if not token:
                logger.error(
                    f"[AUTH] OAuth2 response missing 'access_token': {response.text[:500]}"
                )
                return None

            logger.info(
                f"[AUTH] Successfully acquired OAuth2 token from {token_endpoint} "
                f"(client_id={client_id[:8]}...)"
            )
            return token

        except Exception as e:
            logger.error(f"[AUTH] OAuth2 token acquisition failed: {e}")
            return None

    async def _fetch_password_token(
        self, token_url: str, username: str, password: str, auth_config: dict[str, Any]
    ) -> str | None:
        """POST username/password to token URL and extract token from response."""
        content_type = auth_config.get("content_type", "application/json")
        token_field = auth_config.get("token_field", "access_token")

        body = {"username": username, "password": password}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                if "json" in content_type:
                    response = await client.post(
                        token_url,
                        json=body,
                        headers={"Content-Type": content_type},
                    )
                else:
                    response = await client.post(
                        token_url,
                        data=body,
                        headers={"Content-Type": content_type},
                    )

            if response.status_code != 200:
                logger.error(
                    f"[AUTH] Password token request failed: status={response.status_code}, "
                    f"url={token_url}, body={response.text[:500]}"
                )
                return None

            resp_json = response.json()

            # Support nested token field (e.g. "data.token")
            token = resp_json
            for part in token_field.split("."):
                if isinstance(token, dict):
                    token = token.get(part)
                else:
                    token = None
                    break

            if not token or not isinstance(token, str):
                logger.error(
                    f"[AUTH] Password token response missing field '{token_field}': "
                    f"{resp_json}"
                )
                return None

            logger.info(
                f"[AUTH] Successfully acquired password token from {token_url} "
                f"(user={username})"
            )
            return token

        except Exception as e:
            logger.error(f"[AUTH] Password token acquisition failed: {e}")
            return None

    # ── Azure AI Foundry (Entra ID) ────────────────────────────────────────────

    async def _resolve_azure_ad(self, auth_config: dict[str, Any]) -> dict[str, str]:
        """Acquire an Entra ID (Azure AD) token via client_credentials.

        Config fields: ``tenant_id``, ``client_id``, ``client_secret``, and an
        optional ``scope`` (defaults to Azure AI Foundry). Returns a Bearer
        ``Authorization`` header.
        """
        tenant_id = auth_config.get("tenant_id")
        client_id = auth_config.get("client_id")
        client_secret = auth_config.get("client_secret")
        scope = auth_config.get("scope") or DEFAULT_AZURE_SCOPE

        if not tenant_id or not client_id or not client_secret:
            logger.warning(
                "Azure AD auth config missing required fields (tenant_id, client_id, "
                "client_secret). Proceeding without token."
            )
            return {}

        token_endpoint = (
            auth_config.get("token_endpoint")
            or f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
        )

        key = self._cache_key(auth_config)
        ttl = auth_config.get("token_ttl_seconds", DEFAULT_TOKEN_TTL_SECONDS)

        cached = self._token_cache.get(key)
        if cached and (time.time() - cached[1]) < ttl:
            token = cached[0]
        else:
            key_lock = await self._get_key_lock(key)
            async with key_lock:
                cached = self._token_cache.get(key)
                if cached and (time.time() - cached[1]) < ttl:
                    token = cached[0]
                else:
                    token = await self._fetch_oauth2_token(
                        token_endpoint, client_id, client_secret, scope
                    )
                    if token:
                        self._token_cache[key] = (token, time.time())

        if not token:
            return {}

        header_name = auth_config.get("header_name", "Authorization")
        prefix = auth_config.get("prefix", "Bearer")
        header_value = f"{prefix} {token}" if prefix else token
        return {header_name: header_value}

    # ── Vertex AI / GCP service account ────────────────────────────────────────

    @staticmethod
    def _load_gcp_service_account_info(
        auth_config: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Load the GCP service-account info dict from the auth config.

        Accepts either ``service_account_info`` (dict) or ``service_account_json``
        (a JSON string). Returns None when neither is present/parseable.
        """
        info = auth_config.get("service_account_info")
        if isinstance(info, dict) and info:
            return info

        raw = auth_config.get("service_account_json")
        if isinstance(raw, str) and raw.strip():
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return parsed
            except (ValueError, TypeError):
                logger.error("[AUTH] GCP service_account_json is not valid JSON.")
        return None

    @staticmethod
    def _gcp_scopes(auth_config: dict[str, Any]) -> list[str]:
        """Resolve the GCP OAuth2 scopes from config (falls back to cloud-platform)."""
        scopes = auth_config.get("scopes") or auth_config.get("scope")
        if isinstance(scopes, str) and scopes.strip():
            return [s.strip() for s in scopes.split() if s.strip()]
        if isinstance(scopes, (list, tuple)) and scopes:
            return [str(s) for s in scopes]
        return list(DEFAULT_GCP_SCOPES)

    async def _resolve_gcp_service_account(
        self, auth_config: dict[str, Any]
    ) -> dict[str, str]:
        """Acquire a GCP OAuth2 access token from a service account.

        Config fields: ``service_account_info`` (dict) or ``service_account_json``
        (JSON string), plus optional ``scopes``. Returns a Bearer ``Authorization``
        header.
        """
        info = self._load_gcp_service_account_info(auth_config)
        if not info:
            logger.warning(
                "GCP auth config missing service account (service_account_info or "
                "service_account_json). Proceeding without token."
            )
            return {}

        key = self._cache_key(auth_config)
        ttl = auth_config.get("token_ttl_seconds", DEFAULT_TOKEN_TTL_SECONDS)

        cached = self._token_cache.get(key)
        if cached and (time.time() - cached[1]) < ttl:
            token = cached[0]
        else:
            key_lock = await self._get_key_lock(key)
            async with key_lock:
                cached = self._token_cache.get(key)
                if cached and (time.time() - cached[1]) < ttl:
                    token = cached[0]
                else:
                    token = await self._fetch_gcp_token(
                        info, self._gcp_scopes(auth_config)
                    )
                    if token:
                        self._token_cache[key] = (token, time.time())

        if not token:
            return {}

        header_name = auth_config.get("header_name", "Authorization")
        prefix = auth_config.get("prefix", "Bearer")
        header_value = f"{prefix} {token}" if prefix else token
        return {header_name: header_value}

    async def _fetch_gcp_token(
        self, service_account_info: dict[str, Any], scopes: list[str]
    ) -> str | None:
        """Mint a GCP OAuth2 access token from a service account via google-auth.

        The blocking google-auth refresh (a network call) is run in a thread
        executor to avoid blocking the event loop.
        """
        try:
            from google.auth.transport.requests import Request as GoogleAuthRequest
            from google.oauth2 import service_account as gcp_service_account
        except ImportError:
            logger.error(
                "[AUTH] google-auth is not installed; cannot acquire GCP token. "
                "Install 'google-auth' to enable Vertex AI / GCP agents."
            )
            return None

        def _refresh() -> str | None:
            credentials = gcp_service_account.Credentials.from_service_account_info(
                service_account_info, scopes=scopes
            )
            credentials.refresh(GoogleAuthRequest())
            return credentials.token

        try:
            loop = asyncio.get_event_loop()
            token = await loop.run_in_executor(None, _refresh)
            if not token:
                logger.error("[AUTH] GCP token refresh returned empty token.")
                return None
            logger.info(
                "[AUTH] Successfully acquired GCP access token "
                f"(sa={service_account_info.get('client_email', 'unknown')})"
            )
            return token
        except Exception as e:
            logger.error(f"[AUTH] GCP token acquisition failed: {e}")
            return None

    # ── AWS Bedrock AgentCore (SigV4) ──────────────────────────────────────────

    def sign_request(
        self,
        auth_config: dict[str, Any],
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes,
    ) -> dict[str, str]:
        """Compute AWS SigV4 signing headers for a fully-formed request.

        Unlike token-based auth, SigV4 must sign the exact request (method, URL,
        headers, and body bytes). Returns the additional headers to merge into the
        outgoing request (``Authorization``, ``X-Amz-Date``, ``X-Amz-Security-Token``
        when a session token is used, and ``X-Amz-Content-SHA256``).

        Config fields: ``region``, ``service`` (default ``bedrock-agentcore``),
        ``access_key_id``, ``secret_access_key``, and optional ``session_token``.

        Note: only JSON / form request bodies are supported. Multipart bodies are
        not signable via this path.
        """
        access_key = auth_config.get("access_key_id") or auth_config.get("aws_access_key_id")
        secret_key = auth_config.get("secret_access_key") or auth_config.get(
            "aws_secret_access_key"
        )
        session_token = auth_config.get("session_token") or auth_config.get(
            "aws_session_token"
        )
        region = auth_config.get("region") or auth_config.get("aws_region")
        service = auth_config.get("service") or DEFAULT_SIGV4_SERVICE

        if not access_key or not secret_key or not region:
            logger.warning(
                "SigV4 auth config missing required fields (access_key_id, "
                "secret_access_key, region). Proceeding without signature."
            )
            return {}

        try:
            from botocore.auth import SigV4Auth
            from botocore.awsrequest import AWSRequest
            from botocore.credentials import Credentials
        except ImportError:
            logger.error(
                "[AUTH] botocore is not installed; cannot sign SigV4 request. "
                "Install 'botocore' to enable AWS Bedrock AgentCore agents."
            )
            return {}

        try:
            credentials = Credentials(
                access_key=str(access_key),
                secret_key=str(secret_key),
                token=str(session_token) if session_token else None,
            )
            # Exclude Content-Length/Host so botocore/httpx compute them consistently.
            sign_headers = {
                k: v
                for k, v in (headers or {}).items()
                if k.lower() not in ("content-length", "host", "authorization")
            }
            aws_request = AWSRequest(
                method=method.upper(),
                url=url,
                data=body or b"",
                headers=sign_headers,
            )
            SigV4Auth(credentials, str(service), str(region)).add_auth(aws_request)

            signed = dict(aws_request.headers.items())
            result: dict[str, str] = {}
            for key, value in signed.items():
                lk = key.lower()
                if lk == "authorization" or lk.startswith("x-amz"):
                    result[key] = value
            logger.info(
                f"[AUTH] Signed SigV4 request for service={service} region={region} "
                f"(method={method.upper()})"
            )
            return result
        except Exception as e:
            logger.error(f"[AUTH] SigV4 request signing failed: {e}")
            return {}

    def invalidate(self, auth_config: dict[str, Any] | None) -> None:
        """Invalidate cached token for a given auth config (e.g. on 401 retry)."""
        if not auth_config:
            return
        key = self._cache_key(auth_config)
        self._token_cache.pop(key, None)


# Module-level singleton accessor
def get_auth_provider() -> AgentAuthProvider:
    """Get the singleton AgentAuthProvider instance."""
    return AgentAuthProvider()
