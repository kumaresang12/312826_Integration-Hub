"""
Agent Auth Provider - Universal authentication handler for agent execution.

Supports multiple auth types:
- jwt (OAuth2 client_credentials): POST to token_endpoint with client_id, client_secret, scope
- username_password: POST credentials to token_url, extract token from response
- api_key: Static key passed in header (no token acquisition needed)
- none: No authentication

Includes in-memory token caching with TTL-based refresh and per-key locking
to prevent thundering herd on concurrent requests.
"""

import asyncio
import hashlib
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Default token TTL: 50 minutes (most OAuth tokens expire at 60 min)
DEFAULT_TOKEN_TTL_SECONDS = 3000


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
        auth_type = auth_config.get("type", "")
        if auth_type == "jwt":
            raw = f"jwt|{auth_config.get('token_endpoint', '')}|{auth_config.get('client_id', '')}"
        elif auth_type == "username_password":
            raw = f"pwd|{auth_config.get('token_url', '')}|{auth_config.get('username', '')}"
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

        auth_type = auth_config.get("type", "none")

        if auth_type in ("none", ""):
            return {}

        if auth_config.get("token"):
            header_name = auth_config.get("header_name", "Authorization")
            prefix = auth_config.get("prefix", "Bearer")
            token = str(auth_config["token"])
            normalized = (str(auth_type) or "").strip().lower()
            if normalized in ("apikey", "api_key"):
                return {header_name: token}
            header_value = f"{prefix} {token}" if prefix else token
            return {header_name: header_value}

        if auth_type in ("jwt", "oauth", "oauth2"):
            return await self._resolve_jwt(auth_config)
        elif auth_type == "username_password":
            return await self._resolve_username_password(auth_config)
        elif auth_type == "api_key":
            return self._resolve_api_key(auth_config)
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
