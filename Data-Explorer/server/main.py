"""FastAPI application for the Data Explorer (read-only)."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import db
from .config import settings

logger = logging.getLogger(__name__)
UI_DIR = Path(__file__).resolve().parent.parent / "ui"


@asynccontextmanager
async def _lifespan(_: FastAPI):
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    await db.init_db()
    yield
    await db.shutdown_db()


# Curated cross-service dataflow — how records move through EM / CPE / Cognee.
# Rendered client-side as a Mermaid flowchart; kept here as the single source
# of truth so it stays close to the schema it describes.
_DATAFLOW = {
    "title": "Enterprise Memory + Common Policy Engine — data & control flow",
    "legend": [
        {"key": "em", "label": "em schema (Enterprise Memory)"},
        {"key": "policy", "label": "policy schema (Common Policy Engine)"},
        {"key": "ext", "label": "external store / service"},
    ],
    "mermaid": """flowchart TD
    U([User / API client]) -->|POST /collections| C["em.em_collections<br/>(PK name)"]:::em
    U -->|POST /collections/&#123;id&#125;/files| F["em.em_files<br/>(PK id, FK collection)"]:::em
    F -->|raw bytes| MINIO[("Raw MinIO<br/>draft bucket")]:::ext
    C -.->|profile| PROF["em.em_collection_profiles<br/>(PK collection_name)"]:::em
    U -->|repo import| RJ["em.em_repo_jobs<br/>(PK job_id)"]:::em

    F -->|Policy Scan| SR["em.em_policy_scan_runs<br/>(PK run_id)"]:::em
    SR --> SS["em.em_policy_scan_state<br/>(PK collection_name, filename)"]:::em
    SR -->|POST /v1/evaluate| PT["policy.policy_templates<br/>(PK policy_id, tenant_id)"]:::policy
    PT -->|category=alert & approved| VIOL{{"violations<br/>(per document)"}}:::policy

    VIOL -->|build alert| A["em.em_alerts<br/>(PK uid)<br/>FK collection_name -> em_collections<br/>FK document_pk -> em_files<br/>soft link definition_id -> policy_templates"]:::em
    A --> AE["em.em_alert_events<br/>(PK id, FK alert_uid)"]:::em

    F -->|Cognify (if scans clean)| KG[("Cognee graph +<br/>vector store")]:::ext
    A -.->|collection rollup| UIagg([EM UI: aggregated alerts]):::ext

    classDef em fill:#0e2a47,stroke:#38bdf8,color:#e2e8f0;
    classDef policy fill:#2a1e47,stroke:#a78bfa,color:#e2e8f0;
    classDef ext fill:#1e293b,stroke:#64748b,color:#cbd5e1;
""",
    "steps": [
        "User creates a collection (em_collections) and uploads files (em_files); raw bytes land in the MinIO draft bucket.",
        "Policy Scan opens a run (em_policy_scan_runs) and tracks per-file progress (em_policy_scan_state).",
        "EM calls the Common Policy Engine /v1/evaluate against policy_templates; only enabled + active + approved definitions run.",
        "Violations are grouped per document and written as em_alerts (category = policy | alert), with FKs to the collection and document, plus a soft link to the originating policy definition.",
        "Each status change on an alert is appended to em_alert_events.",
        "When scans are clean, Cognify builds the knowledge graph / vectors in the Cognee stores.",
    ],
}


def create_app() -> FastAPI:
    app = FastAPI(
        title="Data Explorer",
        version="1.0.0",
        description="Read-only browser for EM + Policy + Cognee tables, keys and dataflows.",
        lifespan=_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {"status": "ok", "service": "data-explorer", "schemas": settings.allowed_schemas}

    if UI_DIR.is_dir():
        @app.get("/")
        async def ui_root() -> FileResponse:
            return FileResponse(
                UI_DIR / "index.html",
                headers={"Cache-Control": "no-store, must-revalidate"},
            )

    @app.get("/api/schemas")
    async def api_schemas() -> list[dict]:
        return await db.list_schemas()

    @app.get("/api/tables/{schema}")
    async def api_tables(schema: str) -> list[dict]:
        try:
            return await db.list_tables(schema)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc

    @app.get("/api/tables/{schema}/{table}/columns")
    async def api_columns(schema: str, table: str) -> list[dict]:
        try:
            return await db.get_columns(schema, table)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.get("/api/tables/{schema}/{table}/rows")
    async def api_rows(
        schema: str,
        table: str,
        limit: int = Query(settings.default_row_limit, ge=1),
        offset: int = Query(0, ge=0),
    ) -> dict:
        try:
            return await db.get_rows(schema, table, limit=limit, offset=offset)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.get("/api/relationships")
    async def api_relationships(
        schemas: str | None = Query(None, description="comma list; defaults to all allowed"),
    ) -> dict:
        wanted = [s.strip() for s in schemas.split(",")] if schemas else None
        return await db.get_relationships(wanted)

    @app.get("/api/dataflow")
    async def api_dataflow() -> dict:
        return _DATAFLOW

    return app


app = create_app()
