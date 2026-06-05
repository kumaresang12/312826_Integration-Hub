"""Portable launcher for the upstream Cognee 1.1 server.

This script wraps ``python -m cognee.api.client`` with **one** runtime
monkey-patch and changes nothing inside the cognee package itself, so a
``pip install --force-reinstall`` (or fresh deploy) is a no-op for this
workaround.

Why the patch?
==============

Cognee's ``LiteLLMEmbeddingEngine.embed_text`` always forwards
``dimensions=`` to ``litellm.aembedding``. LiteLLM's OpenAI-compatibility
code path (``litellm/utils.py``, function ``get_optional_params_embeddings``)
raises ``UnsupportedParamsError`` for any model name that doesn't start
with ``text-embedding-3-`` — and that branch raises **before** it consults
``litellm.drop_params``. The hint in litellm's own error message
("``set litellm.drop_params = True``") therefore does not actually fix
this case.

For our setup the embedding model is ``bedrock/cohere.embed-multilingual-v3``
fronted by a LiteLLM proxy. Cohere returns 1024-dim vectors natively, so
the ``dimensions`` kwarg is redundant anyway — we can safely strip it
before each call.

How the patch works
===================

We monkey-patch ``litellm.aembedding`` (the single function that the
engine ultimately calls) to drop a ``dimensions`` kwarg if present, then
delegate to the original. Nothing inside cognee is touched.

Operator instructions
=====================

Run this instead of ``python -m cognee.api.client``::

    cd C:\\Projects\\Reinv.AI\\cognee
    .\\.venv\\Scripts\\Activate.ps1
    python C:\\Projects\\Reinv.AI\\Branch\\May22\\IH\\Cognee-Service\\run_upstream_cognee.py

The cognee venv must be active so this script's interpreter resolves the
``cognee`` and ``litellm`` modules from there. The cognee ``.env`` (in
the venv's working directory) is loaded by cognee itself on import.

Removing the patch in the future
================================

If upstream cognee or litellm fixes the ``drop_params``/``dimensions``
gap (or if the LiteLLM proxy exposes the Cohere alias as
``text-embedding-3-...``), delete the ``_apply_litellm_dimensions_patch``
call below and run plain ``python -m cognee.api.client``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any


def _load_upstream_env() -> Path:
    """Load the upstream cognee ``.env`` into ``os.environ`` *before* we read paths.

    Cognee uses ``pydantic-settings.BaseSettings`` with ``env_file=".env"``
    to populate ``DATA_ROOT_DIRECTORY`` / ``SYSTEM_ROOT_DIRECTORY`` /
    ``CACHE_ROOT_DIRECTORY``. That happens lazily on first
    ``get_base_config()`` call — well after this launcher runs. Without
    a manual load step, ``os.environ.get(...)`` returns ``None`` here
    and we'd create the *default* ``.cognee_system`` / ``.data_storage``
    / ``.cognee_cache`` directories rather than the configured ones,
    so startup database initialization could still hit
    ``unable to open database file`` against the actual configured
    path.

    Behaviour:
      1. If a ``.env`` exists in CWD, load it (typical operator setup:
         CWD is ``C:\\Projects\\Reinv.AI\\cognee``).
      2. ``override=False`` so genuine env vars (CI / container) win.
      3. If ``python-dotenv`` isn't importable (it ships with cognee
         via ``pydantic-settings``, but we don't want a hard dep here)
         we silently fall back to whatever ``os.environ`` already has.
    """
    cwd_env = Path.cwd() / ".env"
    if not cwd_env.is_file():
        return cwd_env
    try:
        from dotenv import load_dotenv  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] python-dotenv not available — "
            "relying on existing os.environ for storage paths",
            file=sys.stderr,
        )
        return cwd_env
    load_dotenv(dotenv_path=cwd_env, override=False)
    print(f"[run_upstream_cognee] loaded env from {cwd_env}")
    return cwd_env


def _ensure_storage_directories() -> None:
    """Pre-create the storage roots cognee writes into.

    Why this is necessary
    ---------------------
    With ``ENABLE_BACKEND_ACCESS_CONTROL=true``, cognee forces
    ``REQUIRE_AUTHENTICATION=true`` and runs startup database
    initialization over its SQLite user/principal/permission tables.
    The SQLite
    driver only opens (it doesn't ``mkdir -p``) the file, so when the
    ``${SYSTEM_ROOT_DIRECTORY}/databases/`` directory is missing the
    migration fails with::

        sqlite3.OperationalError: unable to open database file

    The roots themselves (``DATA_ROOT_DIRECTORY``,
    ``SYSTEM_ROOT_DIRECTORY``, ``CACHE_ROOT_DIRECTORY``) are read from
    ``os.environ``, which we populated via :func:`_load_upstream_env`
    immediately above. Cognee defaults to ``./.data_storage`` /
    ``./.cognee_system`` / ``./.cognee_cache`` relative to CWD when
    they aren't set, so we fall back to those.

    Idempotent: ``mkdir(parents=True, exist_ok=True)`` is a no-op when
    the directory already exists. Safe to run on every launch.
    """
    cwd = Path.cwd()
    data_root = Path(os.environ.get("DATA_ROOT_DIRECTORY") or (cwd / ".data_storage"))
    system_root = Path(
        os.environ.get("SYSTEM_ROOT_DIRECTORY") or (cwd / ".cognee_system")
    )
    cache_root = Path(os.environ.get("CACHE_ROOT_DIRECTORY") or (cwd / ".cognee_cache"))

    # SQLite ``cognee_db`` file lives at SYSTEM_ROOT_DIRECTORY/databases/.
    # See cognee/infrastructure/databases/relational/config.py: RelationalConfig
    # fills ``db_path = os.path.join(system_root_directory, "databases")``.
    databases_dir = system_root / "databases"

    for path in (data_root, system_root, cache_root, databases_dir):
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            print(
                f"[run_upstream_cognee] WARNING: could not create {path}: {exc}",
                file=sys.stderr,
            )

    print(
        f"[run_upstream_cognee] storage roots ready: "
        f"data={data_root} system={system_root} cache={cache_root} "
        f"(plus {databases_dir})"
    )


def _disable_alembic_startup_migrations() -> None:
    """Disable Alembic and run ORM bootstrap + vector migrations only.

    This launcher-level patch bypasses ``cognee.run_migrations.run_migrations``
    and replaces ``run_startup_migrations`` with a minimal path that:

      1. Ensures relational base tables exist via ``create_database()``.
      2. Runs vector migrations if available.

    Use this when you explicitly want startup without Alembic script execution.
    """
    try:
        import cognee.run_migrations as _cog_mig  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] cognee.run_migrations not importable — "
            "cannot disable alembic startup",
            file=sys.stderr,
        )
        return

    if getattr(_cog_mig.run_startup_migrations, "_no_alembic_patched", False):
        return

    _original_run_vector = getattr(_cog_mig, "run_vector_migrations", None)

    async def _run_startup_no_alembic() -> None:
        from cognee.infrastructure.databases.relational import (
            get_relational_engine,
        )

        db_engine = get_relational_engine()
        await db_engine.create_database()
        print(
            "[run_upstream_cognee] ensured base ORM tables exist "
            "(alembic disabled)"
        )

        if _original_run_vector is not None:
            await _original_run_vector()
            print("[run_upstream_cognee] vector migrations completed")

    async def _noop_run_migrations() -> None:
        print("[run_upstream_cognee] skipped run_migrations() (alembic disabled)")

    _run_startup_no_alembic._no_alembic_patched = True  # type: ignore[attr-defined]
    _cog_mig.run_startup_migrations = _run_startup_no_alembic
    _cog_mig.run_migrations = _noop_run_migrations
    print("[run_upstream_cognee] disabled alembic startup path")


def _apply_sqlite_concurrency_patch() -> None:
    """Force every aiosqlite connection cognee opens into WAL mode +
    a long ``busy_timeout`` so concurrent writers never trip
    ``OperationalError: database is locked``.

    Why the patch?
    ==============

    Cognee 1.1 defaults to SQLite (via aiosqlite) for the relational
    store. SQLite serialises writes — only one writer can hold the
    write lock at a time. The cognee SQLAlchemy adapter
    (``cognee/infrastructure/databases/relational/sqlalchemy/SqlAlchemyAdapter.py``)
    creates the engine with::

        create_async_engine(
            connection_string,
            poolclass=NullPool,
            connect_args={**{"timeout": 30}, **final_connect_args},
        )

    That sets aiosqlite's connect-level ``timeout`` (which Python's
    sqlite3 driver maps to ``busy_timeout`` in milliseconds × 1000),
    but does NOT enable WAL mode and does NOT change
    ``synchronous``. The default rollback-journal mode means *any*
    write transaction blocks every reader AND every other writer for
    its whole duration, and cognify's internal pipelines fan out
    writes onto multiple aiosqlite connections — so the second
    writer just sees ``database is locked`` instantly.

    Observed symptom (with the per-file serialised ``cognee.add``
    workaround in Cognee-CodeGraph already in place)::

        OperationalError: database is locked
        [SQL: UPDATE data SET token_count=?, updated_at=? WHERE data.id = ?]

    That ``token_count`` UPDATE is emitted by tasks inside
    ``cognee.cognify`` (extract_chunks → write back token counts),
    which runs intra-pipeline concurrency that the CodeGraph
    serialisation cannot reach.

    How the patch works
    ===================

    We wrap ``SQLAlchemyAdapter.__init__`` so that for every NEW
    adapter instance whose connection string targets sqlite, we
    register a SQLAlchemy ``connect`` event listener on the
    underlying ``engine.sync_engine``. The listener runs four
    PRAGMAs on every fresh aiosqlite connection — including those
    cognee opens lazily long after this launcher exits:

      * ``journal_mode=WAL`` — Write-Ahead Logging. Concurrent
        readers don't block the writer (and vice-versa); only
        writer-vs-writer still serialises.
      * ``busy_timeout=60000`` — when a writer DOES collide with
        another writer, sleep up to 60 seconds for the lock instead
        of erroring out immediately. 60s easily covers normal
        cognify batches (the actual write transactions are short;
        the LLM calls happen OUTSIDE the open transaction).
      * ``synchronous=NORMAL`` — safe under WAL, much faster than
        ``FULL`` because it doesn't fsync after every transaction.
        SQLite still survives OS crashes, only loses the very last
        in-flight transaction on a HARD power loss.
      * ``temp_store=MEMORY`` — keep temp tables / sort buffers in
        RAM. Trivial speed-up for cognify's many small JOINs.

    Idempotent: the wrapper carries a marker attribute and bails
    if re-applied. The PRAGMAs themselves are also idempotent.

    Removing the patch in the future
    ================================

    Once upstream cognee tunes SQLite itself (target: set
    ``PRAGMA journal_mode=WAL`` + ``PRAGMA busy_timeout=...`` in
    ``SQLAlchemyAdapter.__init__``'s connect event), delete this
    function and the ``_apply_sqlite_concurrency_patch()`` call in
    ``main()``. Switching the upstream to PostgreSQL also makes
    this patch a no-op (the wrapper only acts on sqlite engines).
    """
    try:
        from cognee.infrastructure.databases.relational.sqlalchemy.SqlAlchemyAdapter import (  # type: ignore[import-not-found]
            SQLAlchemyAdapter,
        )
        from sqlalchemy import event  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] cognee SQLAlchemyAdapter not importable — "
            "skipping SQLite concurrency patch",
            file=sys.stderr,
        )
        return

    if getattr(SQLAlchemyAdapter.__init__, "_sqlite_concurrency_patched", False):
        return

    _original_adapter_init = SQLAlchemyAdapter.__init__

    def _patched_adapter_init(
        self: Any,
        connection_string: str,
        connect_args: Any = None,
        pool_args: Any = None,
    ) -> None:
        # Let cognee build the engine normally first.
        _original_adapter_init(
            self,
            connection_string,
            connect_args=connect_args,
            pool_args=pool_args,
        )

        # Only sqlite needs PRAGMA tuning. Other dialects (postgres,
        # mysql, ...) ignore this block entirely.
        if "sqlite" not in connection_string:
            return

        engine = getattr(self, "engine", None)
        if engine is None:
            return

        # For async engines, SQLAlchemy exposes the sync facade
        # via ``.sync_engine``; that's what event hooks attach to.
        sync_engine = getattr(engine, "sync_engine", engine)

        @event.listens_for(sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
            # ``dbapi_connection`` here is the AsyncAdapt wrapper
            # around aiosqlite. Its ``cursor()``/``execute()`` are
            # sync facades that internally bridge to the running
            # asyncio loop via SQLAlchemy's greenlet shim, so we
            # can issue PRAGMAs as if this were a regular DB-API
            # connection.
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA busy_timeout=60000")
                cursor.execute("PRAGMA synchronous=NORMAL")
                cursor.execute("PRAGMA temp_store=MEMORY")
            finally:
                cursor.close()

        print(
            f"[run_upstream_cognee] applied SQLite concurrency PRAGMAs "
            f"(WAL + busy_timeout=60s + synchronous=NORMAL) on "
            f"{connection_string}"
        )

    _patched_adapter_init._sqlite_concurrency_patched = True  # type: ignore[attr-defined]
    SQLAlchemyAdapter.__init__ = _patched_adapter_init  # type: ignore[method-assign]
    print(
        "[run_upstream_cognee] installed SQLite concurrency patch on "
        "SQLAlchemyAdapter.__init__ (PRAGMAs apply to every new aiosqlite "
        "connection)"
    )


def _apply_litellm_dimensions_patch() -> None:
    """Wrap ``litellm.aembedding`` to drop the unsupported ``dimensions`` kwarg.

    Idempotent: re-applying is harmless because we attach a marker
    attribute and bail out if it's already present.
    """
    try:
        import litellm  # type: ignore
    except ImportError:
        print(
            "[run_upstream_cognee] litellm is not importable — is the cognee "
            "venv active? Run `.venv\\Scripts\\Activate.ps1` first.",
            file=sys.stderr,
        )
        raise

    if getattr(litellm.aembedding, "_dim_strip_patched", False):
        return

    _original_aembedding = litellm.aembedding

    async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
        if "dimensions" in kwargs:
            kwargs.pop("dimensions", None)
        return await _original_aembedding(*args, **kwargs)

    _patched_aembedding._dim_strip_patched = True  # type: ignore[attr-defined]
    _patched_aembedding.__wrapped__ = _original_aembedding  # type: ignore[attr-defined]

    litellm.aembedding = _patched_aembedding
    print(
        "[run_upstream_cognee] applied dimensions-strip patch on litellm.aembedding"
    )


def _apply_cohere_embedding_truncation_patch() -> None:
    """Truncate Cohere embedding inputs so they never exceed the model limit.

    Why the patch?
    ==============

    The embedding model is ``cohere.embed-multilingual-v3`` (fronted by a
    LiteLLM proxy → Bedrock). Cohere embed caps each input text at ~512
    tokens / ~2048 characters. Cognee's chunker and its generated
    ``TextSummary`` nodes routinely exceed that (observed inputs of
    3000+ chars), and Bedrock rejects the whole batch with **HTTP 422**.

    Critically, litellm surfaces that 422 as ``BadRequestError`` — NOT
    ``ContextWindowExceededError`` — so cognee's built-in split-and-pool
    fallback in ``LiteLLMEmbeddingEngine.embed_text`` (which only catches
    ``ContextWindowExceededError``) never triggers. The call retries 7×
    with backoff and then aborts the entire ``cognify`` pipeline. At
    scale this manifests as a multi-hour "hang" (retry storm across many
    oversize chunks) and the server eventually going unresponsive.

    How the patch works
    ===================

    Wrap ``litellm.aembedding`` (chaining on top of the dimensions-strip
    patch) so that, for any model whose name contains ``cohere``, we:

      * Hard-truncate every input string to ``EMBED_MAX_INPUT_CHARS``
        characters (default 2048) — a deterministic guarantee the
        request stays within the documented Bedrock char limit.
      * Also pass ``truncate="END"`` so Bedrock/Cohere truncates at the
        real *token* boundary if 2048 chars still exceeds 512 tokens for
        very dense text. Belt-and-suspenders.

    Trade-off: content past the limit is not embedded, which can reduce
    retrieval fidelity for very long chunks. That is an accepted POC
    limitation (and itself a finding) — correctness/availability of the
    pipeline takes priority over embedding the tail of oversize chunks.

    Removing the patch in the future
    ================================

    The proper upstream fix is to size chunks to the embedding model's
    max input (or have cognee map provider 422s to
    ``ContextWindowExceededError`` so its split-and-pool path runs).
    Once either lands, delete this function and its call in ``main()``.
    """
    try:
        import litellm  # type: ignore
    except ImportError:
        print(
            "[run_upstream_cognee] litellm not importable — skipping "
            "cohere embedding truncation patch",
            file=sys.stderr,
        )
        return

    if getattr(litellm.aembedding, "_cohere_truncate_patched", False):
        return

    max_chars = int(os.getenv("EMBED_MAX_INPUT_CHARS", "2048"))
    _original_aembedding = litellm.aembedding

    def _truncate_inputs(value: Any) -> Any:
        if isinstance(value, str):
            return value[:max_chars]
        if isinstance(value, list):
            return [
                (item[:max_chars] if isinstance(item, str) else item)
                for item in value
            ]
        return value

    async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
        model = str(kwargs.get("model", ""))
        if "cohere" in model.lower():
            if "input" in kwargs:
                kwargs["input"] = _truncate_inputs(kwargs["input"])
            # Let the model truncate at the true token boundary too.
            kwargs.setdefault("truncate", "END")
        return await _original_aembedding(*args, **kwargs)

    _patched_aembedding._cohere_truncate_patched = True  # type: ignore[attr-defined]
    # Preserve the dimensions-strip marker so a re-run of that patch is
    # still a no-op (the underlying call is already dimension-stripped).
    _patched_aembedding._dim_strip_patched = getattr(  # type: ignore[attr-defined]
        _original_aembedding, "_dim_strip_patched", False
    )
    _patched_aembedding.__wrapped__ = _original_aembedding  # type: ignore[attr-defined]

    litellm.aembedding = _patched_aembedding
    print(
        f"[run_upstream_cognee] applied cohere embedding truncation patch "
        f"(max_chars={max_chars}, truncate=END) on litellm.aembedding"
    )


def _apply_uvicorn_lifespan_bypass_patch() -> None:
    """Bypass uvicorn's ASGI lifespan protocol — known broken on Py 3.14.

    Symptom this fixes
    ------------------
    On Python 3.14.3 + uvicorn 0.47.0, the FastAPI lifespan reaches
    ``yield`` cleanly (confirmed by our trace prints) but uvicorn's
    ``LifespanOn`` handler never marks startup complete, so the port is
    never bound. The server appears hung even though the cognee app is
    fully initialised.

    Strategy
    --------
    We replace ``cognee.api.client.start_api_server`` with a version
    that:

      1. Imports the cognee FastAPI ``app``.
      2. ``async with app.router.lifespan_context(app)``  — runs all
         startup code (migrations, default-user creation, ...) in
         OUR event loop. When this yields, startup is fully done.
      3. Configures uvicorn with ``lifespan="off"`` so it skips its
         own (broken) lifespan handler and immediately binds the port.
      4. ``await server.serve()`` keeps the app running for the
         duration of the lifespan context.

    Net effect: same operational behaviour (migrations run, port
    bound, default user created), without ever invoking the buggy
    uvicorn lifespan code path.

    Idempotent: marker attribute prevents double-application.
    """
    try:
        import cognee.api.client as _client_mod  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] cognee.api.client not importable — "
            "skipping uvicorn lifespan bypass",
            file=sys.stderr,
        )
        return

    if getattr(_client_mod.start_api_server, "_lifespan_bypass", False):
        return

    _original_start = _client_mod.start_api_server

    def _patched_start_api_server(host: str = "0.0.0.0", port: int = 8000) -> None:
        import asyncio as _asyncio
        import uvicorn as _uvicorn

        app = _client_mod.app

        async def _run() -> None:
            print(
                "[run_upstream_cognee/bypass] >> entering lifespan_context "
                "manually (uvicorn lifespan=off)",
                flush=True,
            )
            async with app.router.lifespan_context(app):
                print(
                    "[run_upstream_cognee/bypass] >> lifespan startup complete; "
                    f"starting uvicorn on {host}:{port}",
                    flush=True,
                )
                # NOTE: do NOT pass ``log_config=None``. That suppresses
                # uvicorn's own logger entirely, including the startup
                # banner (``Uvicorn running on http://0.0.0.0:8091``)
                # AND all per-request access lines. The result is a
                # silent process that looks dead from the outside even
                # though it's serving traffic fine. We let uvicorn use
                # its default LOGGING_CONFIG so operators see the
                # banner + access log as usual; ``access_log=True`` is
                # explicit for clarity.
                config = _uvicorn.Config(
                    app,
                    host=host,
                    port=port,
                    lifespan="off",
                    access_log=True,
                )
                server = _uvicorn.Server(config)
                await server.serve()
                print(
                    "[run_upstream_cognee/bypass] << uvicorn server exited; "
                    "running shutdown phase",
                    flush=True,
                )

        _asyncio.run(_run())

    _patched_start_api_server._lifespan_bypass = True  # type: ignore[attr-defined]
    _client_mod.start_api_server = _patched_start_api_server
    print(
        "[run_upstream_cognee] installed uvicorn lifespan bypass "
        "(runs lifespan in our loop, uvicorn lifespan=off)"
    )


def _apply_lifespan_tracing_patch() -> None:
    """Wrap the FastAPI lifespan so we can see what happens AFTER our
    ``get_default_user`` trace runs.

    The user reported the server hanging silently after
    ``<< get_default_user() returned (default_user@example.com)`` was
    logged. Only two lines remain between that and the ``yield`` that
    completes uvicorn startup:

        logger.info("Backend server has started")
        yield

    Both are fast in principle but cognee uses structlog with a file
    handler that has been observed to block under unusual conditions
    (Windows + Python 3.14 + lock contention on the log file).

    We wrap the cognee lifespan to inject plain-print tracing before
    the implicit ``logger.info`` step, around the yield boundary, and
    after the yield (shutdown). Since the cognee app is constructed
    lazily inside ``cognee.api.client``, we hook ``FastAPI.__init__``
    so we can intercept the ``lifespan=`` kwarg at construction time.

    Idempotent: marker attribute prevents double-wrapping.
    """
    try:
        import fastapi  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] fastapi not importable — skipping "
            "lifespan tracing patch",
            file=sys.stderr,
        )
        return

    if getattr(fastapi.FastAPI.__init__, "_lifespan_traced", False):
        return

    _original_init = fastapi.FastAPI.__init__

    def _patched_init(self: Any, *args: Any, **kwargs: Any) -> None:
        original_lifespan = kwargs.get("lifespan", None)
        if original_lifespan is not None and not getattr(
            original_lifespan, "_lifespan_traced", False
        ):
            from contextlib import asynccontextmanager  # noqa: WPS433

            @asynccontextmanager
            async def _traced_lifespan(app: Any) -> Any:
                print(
                    "[run_upstream_cognee] >> lifespan(app) entered "
                    "(startup phase begins)",
                    flush=True,
                )
                try:
                    async with original_lifespan(app) as ctx:
                        print(
                            "[run_upstream_cognee] >> lifespan reached yield "
                            "(startup complete; serving requests now)",
                            flush=True,
                        )
                        yield ctx
                        print(
                            "[run_upstream_cognee] >> lifespan resumed after "
                            "yield (shutdown phase begins)",
                            flush=True,
                        )
                except Exception as exc:
                    print(
                        f"[run_upstream_cognee] !! lifespan raised "
                        f"{exc.__class__.__name__}: {exc}",
                        flush=True,
                    )
                    raise
                finally:
                    print(
                        "[run_upstream_cognee] << lifespan exited",
                        flush=True,
                    )

            _traced_lifespan._lifespan_traced = True  # type: ignore[attr-defined]
            kwargs["lifespan"] = _traced_lifespan
        return _original_init(self, *args, **kwargs)

    _patched_init._lifespan_traced = True  # type: ignore[attr-defined]
    fastapi.FastAPI.__init__ = _patched_init  # type: ignore[method-assign]
    print(
        "[run_upstream_cognee] installed FastAPI lifespan wrapper "
        "(traces startup → yield → shutdown boundary)"
    )


def _force_unbuffered_stdout() -> None:
    """Disable stdout/stderr buffering so trace prints flush immediately.

    Without this, on Windows + Python 3.14, ``print()`` lines emitted by
    our launcher AND uvicorn's ``Application startup complete`` line
    can sit in a buffer until the next forced flush, making it look
    like startup hangs even when the server is fully up.

    Equivalent to ``python -u`` but without requiring the operator to
    change their command line.
    """
    try:
        sys.stdout.reconfigure(line_buffering=True, write_through=True)  # type: ignore[attr-defined]
        sys.stderr.reconfigure(line_buffering=True, write_through=True)  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        # reconfigure() exists on Python 3.7+ TextIOWrappers but may
        # fail under odd console replacements; ignore.
        pass
    # Also set the env var so any subprocess we (or cognee) spawns
    # inherits unbuffered mode.
    os.environ.setdefault("PYTHONUNBUFFERED", "1")


def _preload_libmagic() -> None:
    """Short-circuit ``ctypes.util.find_library`` so ``python-magic`` does not hang.

    Why the patch?
    ==============

    On Windows + Python 3.14, ``magic.loader.load_lib()`` calls
    ``ctypes.util.find_library('magic')`` and four other prefix
    variants. Each call shells out / scans ``%PATH%`` and is
    pathologically slow (observed >180s wall time, effectively a hang)
    on this combo, blocking the entire ``unstructured`` → ``cognee``
    import chain right after the ``auth posture`` log line.

    Crucially, ``magic/__init__.py`` calls ``loader.load_lib()`` at
    module top level, so any monkey-patch of ``magic.loader.load_lib``
    has to be installed *before* the first ``import magic`` runs —
    and we can't safely ``import magic.loader`` ourselves because
    that triggers ``magic/__init__.py`` (the very thing that hangs).

    How the patch works
    ===================

    We intercept ``ctypes.util.find_library`` itself: when called with
    any ``magic``-related name, return the absolute path to the
    bundled ``libmagic.dll`` that ``python-magic-bin`` ships at
    ``site-packages/magic/libmagic/libmagic.dll``. For every other
    name we delegate to the original.

    Result: when ``magic/__init__.py`` later runs and ``load_lib``
    yields ``find_library('magic')`` as the first candidate, it gets
    the absolute path immediately, ``ctypes.CDLL(...)`` succeeds, and
    no other slow ``find_library`` calls run.

    Idempotent: marker attribute on the patched function prevents
    double-wrapping. No-op on non-Windows or when the bundled DLL is
    absent (caller can fall back to the system libmagic or skip
    unstructured loader entirely).
    """
    if sys.platform not in ("win32", "cygwin"):
        return

    # Locate the bundled DLL without importing ``magic`` (that import
    # is what hangs). ``python-magic-bin`` always lays it out at
    # ``<site-packages>/magic/libmagic/libmagic.dll``.
    import sysconfig  # noqa: WPS433

    site_packages = sysconfig.get_paths().get("purelib")
    if not site_packages:
        return
    bundled_dll = Path(site_packages) / "magic" / "libmagic" / "libmagic.dll"
    if not bundled_dll.is_file():
        print(
            f"[run_upstream_cognee] libmagic bundled DLL not found at "
            f"{bundled_dll} — skipping preload (python-magic may hang)",
            file=sys.stderr,
        )
        return

    # ``add_dll_directory`` ensures any sibling DLLs the magic library
    # depends on (zlib, regex) are also resolvable when CDLL loads it.
    try:
        os.add_dll_directory(str(bundled_dll.parent))  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        pass

    # libmagic needs its compiled definitions file. python-magic-bin ships
    # ``magic.mgc`` next to the DLL; point libmagic at it explicitly so it
    # doesn't fall back to default Unix paths that don't exist on Windows.
    mgc_file = bundled_dll.parent / "magic.mgc"
    if mgc_file.is_file():
        os.environ.setdefault("MAGIC", str(mgc_file))

    import ctypes.util as _ctypes_util  # noqa: WPS433

    if getattr(_ctypes_util.find_library, "_libmagic_shortcut", False):
        return

    _original_find_library = _ctypes_util.find_library
    _magic_names = {
        "magic", "libmagic", "magic1", "libmagic-1",
        "cygmagic-1", "msys-magic-1",
    }
    _bundled_path = str(bundled_dll)

    def _patched_find_library(name: str) -> Any:
        if name and name.lower() in _magic_names:
            return _bundled_path
        return _original_find_library(name)

    _patched_find_library._libmagic_shortcut = True  # type: ignore[attr-defined]
    _ctypes_util.find_library = _patched_find_library
    print(
        f"[run_upstream_cognee] short-circuited ctypes.util.find_library for "
        f"libmagic → {bundled_dll} (avoids slow %PATH% scan on Windows + Py3.14)"
    )


def main() -> None:
    # Order matters: .env first → os.environ correct → storage paths
    # resolve to the configured locations, not the defaults. Migration
    # patching must be applied before `cognee.api.client` runs startup.
    # FastAPI lifespan wrapper must be applied before FastAPI() runs
    # (i.e. before cognee.api.client imports).
    _force_unbuffered_stdout()
    _load_upstream_env()
    _ensure_storage_directories()
    _preload_libmagic()
    _apply_lifespan_tracing_patch()
    _disable_alembic_startup_migrations()
    _apply_sqlite_concurrency_patch()
    _apply_litellm_dimensions_patch()
    # Must run AFTER the dimensions-strip patch so it chains on top of it.
    _apply_cohere_embedding_truncation_patch()

    # Uvicorn 0.47.0 on Python 3.14.3 has a confirmed-broken ASGI
    # lifespan handler — the lifespan reaches ``yield`` (verified by
    # tracing) but uvicorn never fires its
    # ``Application startup complete`` callback, so the port is never
    # bound. The bypass below runs the lifespan in our own event loop
    # and tells uvicorn ``lifespan="off"`` to skip its broken code path.
    import cognee.api.client as _cognee_api  # type: ignore[import-not-found]
    _apply_uvicorn_lifespan_bypass_patch()

    # IMPORTANT: do NOT use runpy.run_module here. ``runpy.run_module(
    # "cognee.api.client", run_name="__main__")`` re-executes the
    # module in a fresh namespace, which redefines ``start_api_server``
    # locally and ignores our patched version in
    # ``sys.modules['cognee.api.client']``. Instead call the patched
    # function directly — it carries the lifespan bypass.
    host = os.getenv("HTTP_API_HOST", "0.0.0.0")
    port = int(os.getenv("HTTP_API_PORT", "8091"))
    _cognee_api.start_api_server(host=host, port=port)


if __name__ == "__main__":
    main()
