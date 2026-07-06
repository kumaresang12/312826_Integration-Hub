import os
from typing import Iterable

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware

from .dependency import get_token_claims
from .keycloak import KEYCLOAK_ENABLED

DEFAULT_EXEMPT_PATHS = {
    "/docs",
    "/docs/oauth2-redirect",
    "/openapi.json",
    "/redoc",
}


def _normalize_path(path: str) -> str:
    root_path = (os.getenv("ROOT_PATH", "") or "").rstrip("/")
    if root_path and path.startswith(root_path + "/"):
        return path[len(root_path):] or "/"
    if root_path and path == root_path:
        return "/"
    return path


def _should_skip(path: str, exempt_paths: Iterable[str]) -> bool:
    path = _normalize_path(path)
    if path in exempt_paths:
        return True
    return any(
        path.startswith(prefix.rstrip("/") + "/")
        for prefix in exempt_paths
        if prefix not in {"/"}
    )


class AuthShimMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, exempt_paths: Iterable[str] | None = None):
        super().__init__(app)
        self.exempt_paths = set(exempt_paths or DEFAULT_EXEMPT_PATHS)

    async def dispatch(self, request: Request, call_next):
        if request.method.upper() == "OPTIONS":
            return await call_next(request)

        # Keep middleware behavior aligned with get_token_claims local-dev bypass.
        if not KEYCLOAK_ENABLED:
            return await call_next(request)

        if getattr(request.app.state, "auth_shim_bypass", False):
            return await call_next(request)

        if _should_skip(request.url.path, self.exempt_paths):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        scheme = ""
        token = ""
        if auth_header:
            parts = auth_header.split(None, 1)
            if len(parts) == 2:
                scheme, token = parts[0], parts[1].strip()

        if not auth_header or scheme.lower() != "bearer" or not token:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing Bearer token"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        try:
            request.state.token_claims = await get_token_claims(
                request=request,
                credentials=credentials,
            )
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=exc.headers,
            )

        return await call_next(request)
