"""FastAPI app — unified Integration Hub with LLM proxy, memory, and registry."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager, suppress
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from integration_hub.v2.agents.definitions import get_all_categories
from integration_hub.v2.agents.recovery import recover_runtime_agents
from integration_hub.v2.agents.startup import register_agents_on_marketplace
from integration_hub.v2.config import IntegrationHubConfig, load_config
from integration_hub.v2.db import DatabasePool
from integration_hub.v2.gateway.upstream import (
    AsyncClientFactory,
    HttpxUpstreamGateway,
    default_client_factory,
)
from integration_hub.v2.journey_agents.execution.store import InMemoryExecutionStore
from integration_hub.v2.litellm.mcp_proxy import proxy_mcp_request
from integration_hub.v2.litellm.mcp_server import create_marketplace_mcp_server
from integration_hub.v2.litellm.service import forward_messages, init_model_aliases
from integration_hub.v2.litellm.setup import init_litellm_router, register_mcp_on_litellm
from integration_hub.v2.marketplace.assets import fetch_marketplace_assets, fetch_marketplace_models
from integration_hub.v2.memory.repository import MemoryRepository
from integration_hub.v2.memory.server import create_memory_mcp_server
from integration_hub.v2.memory.tools import handle_save_memory
from integration_hub.v2.reasoning.workflow import (
    ALL_WORKFLOW_STAGES,
    DEFAULT_STAGE,
    serialize_workflow_graph,
)
from integration_hub.v2.registry.routes import create_registry_router
from integration_hub.v2.registry.stages import load_stages_from_db
from integration_hub.v2.service import forward_request
from integration_hub.v2.skills import (
    AGENT_CREATION_SKILLS,
    EXECUTION_SKILLS,
    JOURNEY_PUBLISHING_SKILLS,
    WORKFLOW_SKILLS,
)
from integration_hub.v2.providers.pinkfish.server import (
    PINKFISH_MCP_SERVER_NAME,
    create_pinkfish_mcp_server,
    load_pinkfish_tools,
)
from integration_hub.v2.tools.mcp_server import create_hub_mcp_server
from integration_hub.v2.tools.providers import (
    InvalidCategoryError,
    ensure_tools_synced,
    get_registered_proxy_tool_names,
    mark_tools_dirty,
    reconcile_failed_registrations,
    recover_providers_from_db,
    refresh_proxy_tools_from_gateway,
    register_hub_skills,
    register_mcp_on_marketplace,
    register_provider,
    validate_skills,
)
from integration_hub.v2.tools.workflow_state import DirectWorkflowStateRepository

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from fastapi.responses import Response

_log = logging.getLogger(__name__)

APP_TITLE = "Integration Hub"
_HEALTH_STATUS_FIELD = "status"
_HEALTH_STATUS_OK = "ok"


class _SaveWorkflowStageRequest(BaseModel):
    project_hash: str
    workflow_stage: str


class _SaveArtifactRequest(BaseModel):
    title: str
    content: str
    kind: str
    tags: list[str] | None = None
    project_id: str | None = None


def create_app(  # noqa: PLR0915
    config: IntegrationHubConfig | None = None,
    *,
    client_factory: AsyncClientFactory | None = None,
    register_agents: bool = True,
) -> FastAPI:
    """Build and return the unified Integration Hub ASGI application."""
    runtime_config = config or load_config()
    resolved_factory = client_factory or default_client_factory
    gateway = HttpxUpstreamGateway(
        client_factory=resolved_factory,
        timeout_seconds=runtime_config.timeout_seconds,
    )

    db = DatabasePool()
    memory_repo = MemoryRepository(db)
    workflow_repo = DirectWorkflowStateRepository(memory_repo)
    exec_store = InMemoryExecutionStore()

    # Hub MCP server (workflow tools, agent creation, etc.)
    hub_mcp = create_hub_mcp_server(
        runtime_config.litellm_base,
        workflow_repo,
        memory_repo,
        execution_store=exec_store,
        upstream_model=runtime_config.upstream_model,
        litellm_api_key=runtime_config.litellm_master_key,
    )
    register_hub_skills(
        [
            *AGENT_CREATION_SKILLS,
            *WORKFLOW_SKILLS,
            *JOURNEY_PUBLISHING_SKILLS,
            *EXECUTION_SKILLS,
        ]
    )

    # Marketplace MCP server (agent/tool discovery)
    marketplace_mcp = create_marketplace_mcp_server(
        runtime_config.litellm_base,
        litellm_master_key=runtime_config.litellm_master_key,
    )

    # Memory MCP server
    memory_mcp = create_memory_mcp_server(
        memory_repo,
        host=runtime_config.host,
        port=runtime_config.port,
    )

    # Pinkfish MCP proxy server — mounted at /_pinkfish_mcp, tools populated at startup
    pinkfish_mcp = create_pinkfish_mcp_server()


    async def _startup_registration() -> None:
        await recover_providers_from_db(db.pool)
        await register_agents_on_marketplace(
            runtime_config.litellm_base,
            db.pool,
            litellm_api_key=runtime_config.litellm_master_key,
        )
        await recover_runtime_agents(
            runtime_config.litellm_base,
            litellm_api_key=runtime_config.litellm_master_key,
        )
        await reconcile_failed_registrations(
            hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
        )

        # Register hub's own MCP server on litellm
        await register_mcp_on_litellm(
            runtime_config.litellm_base,
            runtime_config.litellm_auth_header,
            runtime_config.self_base,
        )

        # Load Pinkfish tools and register the proxy on LiteLLM.
        # LiteLLM runs in a Podman container — use host.containers.internal so the
        # container can reach the hub running on the Mac host.
        pinkfish_tool_count = await load_pinkfish_tools(pinkfish_mcp)
        if pinkfish_tool_count:
            container_host = os.environ.get("HUB_CONTAINER_HOST", "host.containers.internal")
            pinkfish_proxy_url = (
                f"http://{container_host}:{runtime_config.port}/v2/_pinkfish_mcp/mcp"
            )
            ok = await register_mcp_on_marketplace(
                PINKFISH_MCP_SERVER_NAME,
                pinkfish_proxy_url,
                runtime_config.litellm_base,
                runtime_config.litellm_master_key,
            )
            if ok:
                _log.info(
                    "Registered Pinkfish MCP proxy (%d tools) at %s",
                    pinkfish_tool_count,
                    pinkfish_proxy_url,
                )
                mark_tools_dirty()

        tools = await refresh_proxy_tools_from_gateway(
            hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
        )
        if tools:
            _log.info("Loaded %d MCP tools from gateway at startup", len(tools))

        max_retries = 3
        delay = 5.0
        for attempt in range(1, max_retries + 1):
            if tools:
                break
            _log.warning(
                "Gateway tool refresh returned no tools; retrying (%d/%d) in %.0fs",
                attempt,
                max_retries,
                delay,
            )
            await asyncio.sleep(delay)
            tools = await refresh_proxy_tools_from_gateway(
                hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
            )
            if tools:
                _log.info("Retry %d loaded %d MCP tools from gateway", attempt, len(tools))
            delay *= 2

        mark_tools_dirty()

    mcp_http_app = hub_mcp.http_app(stateless_http=True, path="/")
    _mcp_lifespan = mcp_http_app.lifespan

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Init DB
        await db.init(runtime_config.database_url)
        await load_stages_from_db(db.pool)

        # Init litellm
        init_model_aliases(runtime_config.litellm_config)
        init_litellm_router(runtime_config)

        task: asyncio.Task[None] | None = None
        if register_agents:
            task = asyncio.create_task(_startup_registration())
        try:
            async with (
                _mcp_lifespan(mcp_http_app),
                marketplace_mcp.session_manager.run(),
                memory_mcp.session_manager.run(),
                pinkfish_mcp.session_manager.run(),
            ):
                try:
                    yield
                finally:
                    if task is not None:
                        task.cancel()
                        with suppress(asyncio.CancelledError):
                            await task
        finally:
            await db.close()

    app = FastAPI(title=APP_TITLE, lifespan=lifespan)

    # ------------------------------------------------------------------
    # x-api-key validation middleware (covers all endpoints except /health)
    # ------------------------------------------------------------------
    _valid_api_keys = frozenset(runtime_config.x_api_keys)
    _public_get_suffixes = frozenset(
        {
            "/health",
            "/workflow/stages",
            "/agents/categories",
            "/marketplace/assets",
        }
    )
    # Canvas polls these GET paths without an API key (dynamic segments, matched by prefix).
    _public_get_prefixes = frozenset(
        {
            "/v2/executions/",
        }
    )
    # Canvas calls these infrastructure endpoints without an API key.
    _public_post_suffixes = frozenset(
        {
            "/providers/register",
            "/mcp",
        }
    )

    @app.middleware("http")
    async def api_key_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        start = time.monotonic()
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        if request.url.query:
            path = f"{path}?{request.url.query}"

        _log.info(
            "[request] %s %s | client=%s | headers=%s",
            request.method, path, client_ip, dict(request.headers),
        )

        normalized_path = request.url.path.rstrip("/") or "/"
        is_public_get = request.method == "GET" and (
            any(normalized_path.endswith(suffix) for suffix in _public_get_suffixes)
            or any(request.url.path.startswith(prefix) for prefix in _public_get_prefixes)
        )
        is_public_post = request.method == "POST" and any(
            normalized_path.endswith(suffix) for suffix in _public_post_suffixes
        )

        if _valid_api_keys and not is_public_get and not is_public_post:
            api_key = request.headers.get("x-api-key")
            if not api_key or api_key not in _valid_api_keys:
                elapsed = time.monotonic() - start
                _log.warning(
                    "[auth-rejected] %s %s | client=%s | elapsed=%.3fs",
                    request.method, path, client_ip, elapsed,
                )
                return JSONResponse(
                    status_code=401,
                    content={"error": "Missing or invalid x-api-key"},
                )

        response = await call_next(request)
        elapsed = time.monotonic() - start
        _log.info(
            "[response] %s %s | status=%d | elapsed=%.3fs",
            request.method, path, response.status_code, elapsed,
        )
        return response

    # Mount MCP servers
    app.mount("/mcp", mcp_http_app)
    app.mount("/_mcp", marketplace_mcp.streamable_http_app())
    app.mount("/_memory_mcp", memory_mcp.streamable_http_app())
    app.mount("/_pinkfish_mcp", pinkfish_mcp.streamable_http_app())

    # Include registry router (litellm management endpoints)
    app.include_router(
        create_registry_router(
            runtime_config.litellm_base,
            runtime_config.litellm_master_key,
            lambda: db.pool,
        )
    )

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {_HEALTH_STATUS_FIELD: _HEALTH_STATUS_OK}

    # ------------------------------------------------------------------
    # Workflow stage endpoints (from Integration Hub)
    # ------------------------------------------------------------------

    @app.get("/workflow/stages")
    async def workflow_stages() -> dict[str, object]:
        return {
            "stages": list(ALL_WORKFLOW_STAGES),
            "default_stage": DEFAULT_STAGE,
        }

    @app.get("/workflow/graph")
    async def workflow_graph() -> dict[str, object]:
        return serialize_workflow_graph()

    @app.get("/agents/categories")
    async def agent_categories() -> dict[str, object]:
        return {"categories": sorted(get_all_categories())}

    # ------------------------------------------------------------------
    # Provider registration (for external providers like Canvas)
    # ------------------------------------------------------------------

    @app.post("/providers/register", response_model=None)
    async def register_provider_endpoint(request: Request) -> dict[str, object] | JSONResponse:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(status_code=400, content={"error": "Invalid JSON"})
        if not isinstance(body, dict) or "name" not in body:
            return JSONResponse(
                status_code=400, content={"error": "Payload must be an object with a 'name' field"}
            )
        try:
            skills = validate_skills(body.get("skills", []))
        except InvalidCategoryError as exc:
            return JSONResponse(
                status_code=422,
                content={
                    "error": str(exc),
                    "categories": sorted(get_all_categories()),
                },
            )
        except ValueError as exc:
            return JSONResponse(
                status_code=422,
                content={"error": f"invalid skills payload: {exc}"},
            )
        result = await register_provider(
            name=body["name"],
            skills=skills,
            hub_mcp=hub_mcp,
            litellm_base=runtime_config.litellm_base,
            db_pool=db.pool,
            mcp_url=body.get("mcp_url"),
            notifications=body.get("notifications"),
            litellm_api_key=runtime_config.litellm_master_key,
        )
        return {"status": result["status"], "provider": result["name"]}

    # ------------------------------------------------------------------
    # Tool management
    # ------------------------------------------------------------------

    @app.get("/tools")
    async def list_proxy_tools() -> dict[str, list[str]]:
        return {"tools": get_registered_proxy_tool_names()}

    @app.post("/tools/sync")
    async def sync_tools() -> dict[str, object]:
        discovered = await refresh_proxy_tools_from_gateway(
            hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
        )
        return {
            "synced": sorted(discovered),
            "registered": get_registered_proxy_tool_names(),
        }

    # ------------------------------------------------------------------
    # Models and marketplace assets
    # ------------------------------------------------------------------

    @app.get("/models")
    async def list_models() -> dict[str, list[dict[str, Any]]]:
        models = await fetch_marketplace_models(
            runtime_config.litellm_base,
            runtime_config.litellm_master_key,
        )
        return {"models": models}

    @app.get("/marketplace/assets")
    async def marketplace_assets() -> dict[str, list[dict[str, Any]]]:
        return await fetch_marketplace_assets(
            runtime_config.litellm_base,
            runtime_config.litellm_master_key,
        )

    # ------------------------------------------------------------------
    # Executions
    # ------------------------------------------------------------------

    @app.get("/executions")
    async def list_executions() -> dict[str, list[dict[str, Any]]]:
        all_execs = await exec_store.list_all()
        return {
            "executions": [
                {
                    "execution_id": e.id,
                    "workflow": e.workflow_name,
                    "journey_name": e.journey_name,
                    "status": e.status.value,
                    "started_at": e.started_at,
                    "completed_at": e.completed_at,
                }
                for e in all_execs
            ]
        }

    @app.get("/executions/{execution_id}", response_model=None)
    async def get_execution(execution_id: str) -> dict[str, Any] | JSONResponse:
        execution = await exec_store.get(execution_id)
        if execution is None:
            return JSONResponse(
                status_code=404,
                content={"error": f"No execution found with ID '{execution_id}'."},
            )
        return {
            "execution_id": execution.id,
            "workflow": execution.workflow_name,
            "journey_name": execution.journey_name,
            "status": execution.status.value,
            "started_at": execution.started_at,
            "completed_at": execution.completed_at,
            "error": execution.error,
            "activities": {
                aid: {
                    "status": a.status.value,
                    "result": a.result,
                    "error": a.error,
                }
                for aid, a in execution.activities.items()
            },
        }

    # ------------------------------------------------------------------
    # LLM forwarding (direct litellm path with reasoning policy)
    # ------------------------------------------------------------------

    @app.post("/v1/messages")
    async def handle_messages(request: Request) -> Response:
        """Anthropic-compatible ``/v1/messages`` with reasoning policy via litellm."""
        await ensure_tools_synced(
            hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
        )
        return await forward_messages(
            request,
            runtime_config.litellm_master_key,
            routing_model=runtime_config.routing_model,
            marketplace_base=runtime_config.litellm_base,
        )

    # ------------------------------------------------------------------
    # MCP Gateway proxy (from asset-marketplace)
    # ------------------------------------------------------------------

    @app.api_route("/gateway/mcp", methods=["GET", "POST", "DELETE"])
    async def mcp_gateway(request: Request) -> Response:
        """Proxy MCP streamable HTTP requests to LiteLLM's MCP Gateway."""
        return await proxy_mcp_request(
            request,
            runtime_config.litellm_base,
            runtime_config.litellm_auth_header,
            "/mcp",
        )

    @app.api_route("/gateway/{server_name}/mcp", methods=["GET", "POST", "DELETE"])
    async def mcp_gateway_namespaced(request: Request, server_name: str) -> Response:
        return await proxy_mcp_request(
            request,
            runtime_config.litellm_base,
            runtime_config.litellm_auth_header,
            f"/{server_name}/mcp",
        )

    # ------------------------------------------------------------------
    # Memory REST API routes (from enterprise-memory)
    # ------------------------------------------------------------------

    @app.get("/api/workflow/stage/{project_hash}", response_model=None)
    async def get_workflow_stage(project_hash: str) -> dict[str, str | None] | JSONResponse:
        state = await memory_repo.get_project_state(project_hash)
        if state is None:
            return JSONResponse(
                {"error": f"No project found with hash '{project_hash}'"},
                status_code=404,
            )
        return {
            "project_hash": state.project_hash,
            "workflow_stage": state.workflow_stage,
            "project_name": state.project_name,
        }

    @app.post("/api/workflow/save-stage")
    async def save_workflow_stage(body: _SaveWorkflowStageRequest) -> dict[str, str | None]:
        state = await memory_repo.upsert_project_state(
            project_hash=body.project_hash,
            workflow_stage=body.workflow_stage,
        )
        return {
            "project_hash": state.project_hash,
            "workflow_stage": state.workflow_stage,
            "project_name": state.project_name,
        }

    @app.post("/api/artifacts")
    async def save_artifact(body: _SaveArtifactRequest) -> dict[str, str | None]:
        result = await handle_save_memory(
            memory_repo,
            title=body.title,
            content=body.content,
            kind=body.kind,
            tags=body.tags,
            project_id=body.project_id,
        )
        existing = await memory_repo.find_by_title_kind_project(
            body.title, body.kind, body.project_id
        )
        return {
            "id": str(existing.id) if existing else None,
            "title": body.title,
            "kind": body.kind,
            "result": result,
        }

    @app.get("/api/artifacts/{title}", response_model=None)
    async def get_artifact(
        title: str,
        kind: str,
        project_id: str | None = None,
    ) -> dict[str, str | None] | JSONResponse:
        record = await memory_repo.find_by_title_kind_project(title, kind, project_id)
        if record is None and project_id is None:
            record = await memory_repo.find_by_title_and_kind(title, kind)
        if record is None:
            return JSONResponse(
                {"error": f"No artifact found: title='{title}', kind='{kind}'"},
                status_code=404,
            )
        return {
            "id": str(record.id),
            "title": record.title,
            "content": record.content,
            "kind": record.kind,
            "project_id": record.project_id,
            "updated_at": record.updated_at.isoformat(),
        }

    # ------------------------------------------------------------------
    # Hub forwarding catch-all (must be last)
    # ------------------------------------------------------------------

    @app.post("/v1/{_rest:path}")
    async def forward_v1_post(request: Request, _rest: str) -> Response:
        if _rest == "messages":
            await ensure_tools_synced(
                hub_mcp, runtime_config.litellm_base, runtime_config.litellm_master_key
            )
        return await forward_request(
            request=request,
            config=runtime_config,
            gateway=gateway,
        )

    return app


def create_v2_app(
    config: IntegrationHubConfig | None = None,
    *,
    client_factory: AsyncClientFactory | None = None,
    register_agents: bool = True,
) -> FastAPI:
    """Wrap the Hub app under the ``/v2`` mount prefix."""
    hub = create_app(config, client_factory=client_factory, register_agents=register_agents)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        async with hub.router.lifespan_context(hub):
            yield

    outer = FastAPI(title=APP_TITLE, lifespan=lifespan)
    outer.mount("/v2", hub)
    return outer


app = create_v2_app()
