"""Registry routes — validation-wrapped litellm management endpoints.

These routes validate incoming registration requests and forward them to
litellm's built-in management API running as a standalone proxy process.

Provider registration routes use the hub's unified asyncpg pool for
direct PostgreSQL persistence.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from json import JSONDecodeError
from typing import TYPE_CHECKING

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from integration_hub.v2.registry.provider_repository import (
    delete_provider,
    get_provider,
    list_providers,
    upsert_provider,
)

from .stages import set_valid_stages
from .validation import (
    ValidationError,
    validate_agent_registration,
    validate_key_generation,
    validate_mcp_server_registration,
    validate_model_registration,
    validate_team_creation,
)

if TYPE_CHECKING:
    import asyncpg

_log = logging.getLogger(__name__)

_INVALID_JSON = {"error": {"type": "invalid_request_error", "message": "Invalid JSON"}}
_INVALID_PAYLOAD = {"error": {"type": "invalid_request_error", "message": "Payload must be object"}}

Validator = Callable[[dict[str, object]], list[ValidationError]]


def create_registry_router(  # noqa: PLR0915
    litellm_base: str,
    litellm_master_key: str | None,
    db_pool_getter: Callable[[], asyncpg.Pool],
) -> APIRouter:
    """Build the registry ``APIRouter``.

    Args:
        litellm_base: Base URL of the litellm proxy.
        litellm_master_key: Optional master key for litellm authentication.
        db_pool_getter: Callable returning the active asyncpg pool.
    """
    router = APIRouter(prefix="/registry", tags=["registry"])

    def _resolve_auth(request: Request) -> str | None:
        auth = request.headers.get("authorization")
        if auth:
            return auth
        if litellm_master_key:
            return f"Bearer {litellm_master_key}"
        return None

    def _litellm_headers(request: Request) -> dict[str, str]:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        auth = _resolve_auth(request)
        if auth:
            headers["Authorization"] = auth
        return headers

    def _validation_response(errors: list[ValidationError]) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "type": "validation_error",
                    "message": "Request validation failed",
                    "errors": [{"field": e.field, "message": e.message} for e in errors],
                }
            },
        )

    def _upstream_error_response(path: str) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={
                "error": {
                    "type": "upstream_connection_error",
                    "message": f"Failed to connect to litellm at {path}",
                }
            },
        )

    async def _parse_json_object(request: Request) -> dict[str, object] | JSONResponse:
        try:
            payload = await request.json()
        except JSONDecodeError:
            return JSONResponse(status_code=400, content=_INVALID_JSON)
        if not isinstance(payload, dict):
            return JSONResponse(status_code=400, content=_INVALID_PAYLOAD)
        return payload

    async def _forward_to_litellm(
        request: Request,
        path: str,
        *,
        json_body: dict[str, object] | None = None,
        method: str = "auto",
    ) -> Response:
        headers = _litellm_headers(request)
        resolved_method = (
            method if method != "auto" else ("POST" if json_body is not None else "GET")
        )
        async with httpx.AsyncClient(base_url=litellm_base) as client:
            try:
                if resolved_method == "DELETE":
                    response = await client.delete(path, headers=headers)
                elif json_body is not None:
                    response = await client.post(path, json=json_body, headers=headers)
                else:
                    response = await client.get(path, headers=headers)
            except httpx.HTTPError:
                return _upstream_error_response(path)

        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers),
        )

    async def _validated_forward(
        request: Request,
        path: str,
        validate: Validator,
    ) -> Response:
        result = await _parse_json_object(request)
        if isinstance(result, JSONResponse):
            return result
        errors = validate(result)
        if errors:
            return _validation_response(errors)
        return await _forward_to_litellm(request, path, json_body=result)

    @router.put("/workflow/stages")
    async def update_workflow_stages(request: Request) -> JSONResponse:
        """Accept the canonical workflow stage list."""
        result = await _parse_json_object(request)
        if isinstance(result, JSONResponse):
            return result
        stages = result.get("stages")
        if (
            not isinstance(stages, list)
            or not stages
            or not all(isinstance(s, str) for s in stages)
        ):
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "type": "validation_error",
                        "message": "stages must be a non-empty list of strings",
                    }
                },
            )
        try:
            pool = db_pool_getter()
        except RuntimeError:
            pool = None
        await set_valid_stages(stages, pool)
        return JSONResponse(content={"status": "ok", "stages": stages})

    @router.post("/model/new")
    async def register_model(request: Request) -> Response:
        return await _validated_forward(request, "/model/new", validate_model_registration)

    @router.post("/key/generate")
    async def generate_key(request: Request) -> Response:
        return await _validated_forward(request, "/key/generate", validate_key_generation)

    @router.post("/team/new")
    async def create_team(request: Request) -> Response:
        return await _validated_forward(request, "/team/new", validate_team_creation)

    @router.post("/agent/new")
    async def register_agent(request: Request) -> Response:
        response = await _validated_forward(request, "/v1/agents", validate_agent_registration)
        if response.status_code == 500 and b"Unique constraint" in response.body:
            return JSONResponse(content={"status": "already_exists"})
        if response.status_code == 400 and b"already exists" in response.body:
            return JSONResponse(content={"status": "already_exists"})
        return response

    @router.get("/agents")
    async def list_agents(request: Request) -> Response:
        return await _forward_to_litellm(request, "/v1/agents")

    async def _delete_mcp_by_name(request: Request, server_name: str) -> int:
        headers = _litellm_headers(request)
        deleted = 0
        try:
            async with httpx.AsyncClient(base_url=litellm_base) as client:
                list_resp = await client.get("/v1/mcp/server", headers=headers)
                if list_resp.status_code >= 400:
                    return 0
                servers = list_resp.json()
                if not isinstance(servers, list):
                    return 0
                for srv in servers:
                    if srv.get("server_name") == server_name:
                        sid = srv.get("server_id")
                        if sid:
                            del_resp = await client.delete(f"/v1/mcp/server/{sid}", headers=headers)
                            if del_resp.status_code < 400:
                                deleted += 1
        except httpx.HTTPError:
            pass
        return deleted

    @router.post("/mcp/new")
    async def register_mcp_server(request: Request) -> Response:
        result = await _parse_json_object(request)
        if isinstance(result, JSONResponse):
            return result
        errors = validate_mcp_server_registration(result)
        if errors:
            return _validation_response(errors)
        server_name = result.get("server_name")
        if isinstance(server_name, str) and server_name:
            await _delete_mcp_by_name(request, server_name)
        return await _forward_to_litellm(request, "/v1/mcp/server", json_body=result)

    @router.get("/mcp/list")
    async def list_mcp_servers(request: Request) -> Response:
        return await _forward_to_litellm(request, "/v1/mcp/server")

    @router.delete("/mcp/{server_name}")
    async def delete_mcp_server(request: Request, server_name: str) -> Response:
        deleted = await _delete_mcp_by_name(request, server_name)
        if deleted == 0:
            return JSONResponse(
                status_code=404,
                content={"error": f"No MCP server found with name '{server_name}'"},
            )
        return JSONResponse(content={"status": "ok", "deleted": deleted})

    @router.put("/provider")
    async def upsert_provider_endpoint(request: Request) -> JSONResponse:
        result = await _parse_json_object(request)
        if isinstance(result, JSONResponse):
            return result
        name = result.get("name")
        if not isinstance(name, str) or not name.strip():
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "type": "validation_error",
                        "message": "name is required and must be a non-empty string",
                    }
                },
            )
        skills = result.get("skills", [])
        if not isinstance(skills, list):
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "type": "validation_error",
                        "message": "skills must be a list when provided",
                    }
                },
            )
        notifications = result.get("notifications", {})
        if not isinstance(notifications, dict):
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "type": "validation_error",
                        "message": "notifications must be an object when provided",
                    }
                },
            )
        mcp_url = result.get("mcp_url")
        if mcp_url is not None and not isinstance(mcp_url, str):
            mcp_url = None
        try:
            row = await upsert_provider(
                db_pool_getter(),
                name=name.strip(),
                mcp_url=mcp_url,
                skills=skills,
                notifications=notifications,
            )
        except Exception:
            _log.exception("Failed to upsert provider '%s'", name)
            return JSONResponse(
                status_code=500,
                content={"error": {"type": "internal_error", "message": "Database error"}},
            )
        return JSONResponse(content={"status": "ok", "provider": row["name"]})

    @router.get("/providers")
    async def list_providers_endpoint() -> JSONResponse:
        try:
            rows = await list_providers(db_pool_getter())
        except Exception:
            _log.exception("Failed to list providers")
            return JSONResponse(
                status_code=500,
                content={"error": {"type": "internal_error", "message": "Database error"}},
            )
        serialisable = []
        for row in rows:
            entry: dict[str, object] = {
                "name": row["name"],
                "mcp_url": row["mcp_url"],
                "skills": row["skills"],
                "notifications": row["notifications"],
            }
            serialisable.append(entry)
        return JSONResponse(content={"providers": serialisable})

    @router.get("/provider/{name}")
    async def get_provider_endpoint(name: str) -> JSONResponse:
        try:
            row = await get_provider(db_pool_getter(), name)
        except Exception:
            _log.exception("Failed to get provider '%s'", name)
            return JSONResponse(
                status_code=500,
                content={"error": {"type": "internal_error", "message": "Database error"}},
            )
        if row is None:
            return JSONResponse(
                status_code=404,
                content={"error": {"type": "not_found", "message": f"Provider '{name}' not found"}},
            )
        return JSONResponse(
            content={
                "name": row["name"],
                "mcp_url": row["mcp_url"],
                "skills": row["skills"],
                "notifications": row["notifications"],
            }
        )

    @router.delete("/provider/{name}")
    async def delete_provider_endpoint(name: str) -> JSONResponse:
        try:
            deleted = await delete_provider(db_pool_getter(), name)
        except Exception:
            _log.exception("Failed to delete provider '%s'", name)
            return JSONResponse(
                status_code=500,
                content={"error": {"type": "internal_error", "message": "Database error"}},
            )
        if not deleted:
            return JSONResponse(
                status_code=404,
                content={"error": {"type": "not_found", "message": f"Provider '{name}' not found"}},
            )
        return JSONResponse(content={"status": "ok", "deleted": name})

    return router
