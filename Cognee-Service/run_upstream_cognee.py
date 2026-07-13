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

import contextvars
import os
import runpy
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
    so the Alembic migration would still hit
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
    ``REQUIRE_AUTHENTICATION=true`` and runs an Alembic migration over
    its SQLite user/principal/permission tables on startup. The SQLite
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


def _apply_alembic_acl_migration_patch() -> None:
    """Make ``ab7e313804ae_permission_system_rework`` safe on fresh DBs.

    Why the patch?
    ==============

    Cognee 1.1 ships an Alembic data migration
    (``cognee/alembic/versions/ab7e313804ae_permission_system_rework.py``)
    that was written to convert an OLDER ``acls`` table shape (column
    ``data_id``) to a NEWER shape (column ``dataset_id``). Its
    ``upgrade()`` calls ``inspector.get_columns("acls")``
    unconditionally — which raises ``sqlalchemy.exc.NoSuchTableError``
    on a freshly-wiped database, because no earlier migration creates
    ``acls`` (the table is created at runtime by
    ``Base.metadata.create_all()`` from the ORM model in
    ``cognee/modules/users/models/ACL.py`` — which already uses the
    NEW shape with ``dataset_id``).

    Net effect on a fresh DB::

        sqlalchemy.exc.NoSuchTableError: acls

    The migration is meaningless on a fresh DB — there's no old data
    to rewrite — so the correct behaviour is to no-op.

    How the patch works
    ===================

    This is a TWO-LAYER patch because Cognee runs Alembic in a
    SUBPROCESS via ``subprocess.run([sys.executable, "-m", "alembic",
    "upgrade", "head"])`` (see ``cognee/run_migrations.py``). Patching
    only the migration module in this process would have zero effect —
    the subprocess has its own Python interpreter and module state.

    Layer 1 (this function): swap ``cognee.run_migrations.run_migrations``
    for an IN-PROCESS variant that uses the alembic library directly
    (``alembic.command.upgrade``). The migration now runs in the same
    interpreter as our launcher, so our other monkey-patches are visible.

    Layer 2 (this function, lower half): wrap
    ``alembic.util.load_python_file`` so that when Alembic loads the
    one problematic migration file, we replace its ``upgrade()`` with
    a guarded version that bails out if ``acls`` is absent.

    Alembic loads each migration via ``importlib.util.spec_from_file_location``
    every call (fresh module instance), so a regular ``import + patch``
    of the migration module would NOT reach the instance Alembic
    executes. Wrapping the loader is the reliable hook.

    Both ``alembic.util`` (the public re-export, which the script
    base uses) and ``alembic.util.pyfiles`` (the source) are patched
    in-place — same function-object swap, two namespaces.

    Idempotent: re-applying either layer is a no-op (marker attrs).

    Removing the patch in the future
    ================================

    Once upstream Cognee guards the call (target: add
    ``if not insp.has_table("acls"): return`` at the top of the
    migration's ``upgrade()``), this whole function can be deleted.
    The in-process ``run_migrations`` override is a side-improvement
    (cleaner error reporting, no subprocess hop) but isn't required
    for correctness once the migration itself is fixed.
    """
    _patch_alembic_loader()
    _patch_cognee_run_migrations()


def _patch_alembic_loader() -> None:
    """Wrap ``alembic.util.load_python_file`` to neutralise the ACL migration on fresh DBs."""
    try:
        from alembic.util import pyfiles as _pyfiles
        from alembic import util as _alembic_util
    except ImportError:
        print(
            "[run_upstream_cognee] alembic not importable — skipping ACL "
            "loader patch",
            file=sys.stderr,
        )
        return

    if getattr(_pyfiles.load_python_file, "_cognee_acl_patched", False):
        return

    _original_load = _pyfiles.load_python_file

    def _patched_load(dir_: Any, filename: Any) -> Any:
        module = _original_load(dir_, filename)
        name = str(filename).rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if name == "ab7e313804ae_permission_system_rework.py":
            _wrap_acl_rework_upgrade(module)
        return module

    def _wrap_acl_rework_upgrade(module: Any) -> None:
        original_upgrade = getattr(module, "upgrade", None)
        if original_upgrade is None:
            return

        import sqlalchemy as sa  # noqa: WPS433
        from alembic import op  # noqa: WPS433

        def _safe_upgrade() -> None:
            conn = op.get_bind()
            insp = sa.inspect(conn)
            if not insp.has_table("acls"):
                print(
                    "[run_upstream_cognee] ab7e313804ae: 'acls' table "
                    "absent (fresh DB) — skipping permission_system_rework "
                    "data migration; table will be created by "
                    "Base.metadata.create_all() with the current shape"
                )
                return
            original_upgrade()

        module.upgrade = _safe_upgrade

    _patched_load._cognee_acl_patched = True  # type: ignore[attr-defined]
    _pyfiles.load_python_file = _patched_load
    _alembic_util.load_python_file = _patched_load
    print(
        "[run_upstream_cognee] applied fresh-DB safety patch on "
        "ab7e313804ae_permission_system_rework (loader hook)"
    )


def _patch_cognee_run_migrations() -> None:
    """Replace cognee's subprocess-based migration runner with an in-process one.

    Cognee 1.1 calls ``subprocess.run([sys.executable, "-m", "alembic",
    "upgrade", "head"])`` (see ``cognee/run_migrations.py``). We swap
    that for ``alembic.command.upgrade(cfg, "head")`` so the migration
    runs in our process — which means our loader patch above is
    active. As a bonus the user sees real exception tracebacks instead
    of captured subprocess stderr.

    Keeps the original ``async def`` signature so callers
    (``run_startup_migrations``) don't need to change.
    """
    try:
        import cognee.run_migrations as _cog_mig  # type: ignore[import-not-found]
    except ImportError:
        print(
            "[run_upstream_cognee] cognee.run_migrations not importable — "
            "skipping in-process migration patch",
            file=sys.stderr,
        )
        return

    if getattr(_cog_mig.run_migrations, "_inprocess_patched", False):
        return

    async def _inprocess_run_migrations() -> None:
        import asyncio as _asyncio
        import os
        import importlib.resources as pkg_resources
        from pathlib import Path
        from alembic.config import Config
        from alembic import command

        # ── 1. Ensure base ORM tables exist (fresh-DB bootstrap) ─────
        # Cognee's initial alembic migration (8057ae7329c2) is a no-op.
        # The base ORM tables (users, principals, permissions, datasets,
        # acls, data, group, group_permission, ...) are NORMALLY created
        # by ``db_engine.create_database()`` — which the lifespan only
        # calls if ``run_startup_migrations()`` RAISES. Our patched
        # migration runner above (and the upstream ACL bug fix) makes
        # the first call SUCCEED, which would silently skip the bootstrap
        # and leave ``users``/``principals``/``acls``/... missing.
        # Symptom: lifespan hangs on ``get_default_user()`` which queries
        # the users table.
        #
        # Calling ``create_database()`` here is idempotent — SQLAlchemy's
        # ``Base.metadata.create_all()`` issues ``CREATE TABLE IF NOT
        # EXISTS`` and no-ops on subsequent runs.
        from cognee.infrastructure.databases.relational import (
            get_relational_engine,
        )
        db_engine = get_relational_engine()
        await db_engine.create_database()
        print(
            "[run_upstream_cognee] ensured base ORM tables exist via "
            "Base.metadata.create_all() (fresh-DB bootstrap)"
        )

        # ── 2. Run alembic migrations in-process ─────────────────────
        # Escape hatch: set COGNEE_SKIP_ALEMBIC_MIGRATIONS=true to boot the
        # server WITHOUT running the alembic version upgrade. Step 1 above
        # already ran create_database() (Base.metadata.create_all), so the
        # base ORM tables exist and the API can start; the only thing
        # skipped here is the *versioned* alembic upgrade. Use this as a
        # temporary unblock when the alembic step itself keeps failing
        # (e.g. in cloud) but you still need the server up — then run the
        # migrations manually later (or unset the flag and restart).
        # Honor BOTH env names: SKIP_RELATIONAL_MIGRATIONS is the one cognee's
        # own run_migrations.py checks — but the launcher REPLACES that function
        # with this in-process runner, so that check never fires here. We must
        # re-check it ourselves (otherwise the flag is a silent no-op under the
        # launcher). COGNEE_SKIP_ALEMBIC_MIGRATIONS is accepted as an alias.
        _skip_truthy = ("1", "true", "yes", "on")
        _skip_alembic = (
            os.environ.get("SKIP_RELATIONAL_MIGRATIONS", "").strip().lower() in _skip_truthy
            or os.environ.get("COGNEE_SKIP_ALEMBIC_MIGRATIONS", "").strip().lower()
            in _skip_truthy
        )
        if _skip_alembic:
            print(
                "[run_upstream_cognee] SKIP_RELATIONAL_MIGRATIONS / "
                "COGNEE_SKIP_ALEMBIC_MIGRATIONS is set — SKIPPING alembic "
                "upgrade (base ORM tables already ensured via create_database). "
                "Run `alembic upgrade head` later to apply versioned migrations."
            )
            return

        package_root = str(pkg_resources.files("cognee"))
        alembic_ini_path = os.path.join(package_root, "alembic.ini")
        script_location_path = os.path.join(package_root, "alembic")

        if not os.path.exists(alembic_ini_path):
            raise FileNotFoundError(
                f"alembic.ini not found at {alembic_ini_path}"
            )
        if not os.path.exists(script_location_path):
            raise FileNotFoundError(
                f"Alembic scripts not found at {script_location_path}"
            )

        def _do_upgrade() -> None:
            # alembic.ini uses a relative ``script_location`` so we set
            # it explicitly to the absolute path; this also removes the
            # need to chdir(package_root) inside alembic itself.
            cfg = Config(alembic_ini_path)
            # ── DB URL / configparser-interpolation hardening ──────────
            # cognee's alembic.ini ships:
            #     sqlalchemy.url = %(SQLALCHEMY_DATABASE_URI)s
            # and env.py renders the engine URL (via URL.render_as_string,
            # which PERCENT-ENCODES the password) into SQLALCHEMY_DATABASE_URI.
            # When the password contains a special char (e.g. cloud RDS
            # ``changeme1234!`` → rendered ``changeme1234%21``) configparser's
            # default BasicInterpolation expands the ``%(...)s`` reference and
            # then re-scans the substituted value, choking on the ``%21`` with
            #     ValueError: invalid interpolation syntax ... at position N
            # (this is the localhost-vs-cloud difference: ``postgres123`` has
            # no ``%``). Two-part fix:
            #   1. Disable interpolation (swap in the no-op base Interpolation)
            #      so a literal ``%`` in the URL is never treated as syntax.
            #   2. Because (1) also neutralises the legitimate
            #      ``%(SQLALCHEMY_DATABASE_URI)s`` substitution, resolve the
            #      engine URL ourselves and set ``sqlalchemy.url`` directly to
            #      the concrete value SQLAlchemy can parse.
            # NOTE: this expects the RAW password in the env (DB_PASSWORD=
            # changeme1234!), NOT a pre-URL-encoded one — cognee builds the
            # URL with sqlalchemy.URL.create(), which encodes raw components
            # itself. A pre-encoded ``%21`` would be double-encoded to ``%2521``
            # and authenticate with the wrong password.
            import configparser as _configparser
            _file_config = cfg.file_config
            if _file_config is not None:
                _file_config._interpolation = _configparser.Interpolation()
            cfg.set_main_option("script_location", script_location_path)
            try:
                _uri = db_engine.db_uri
                _resolved_url = (
                    _uri
                    if isinstance(_uri, str)
                    else _uri.render_as_string(hide_password=False)
                )
                cfg.set_main_option("sqlalchemy.url", _resolved_url)
            except Exception as exc:  # noqa: BLE001
                print(
                    "[run_upstream_cognee] WARNING: could not pre-resolve "
                    f"sqlalchemy.url, falling back to alembic.ini: {exc}",
                    file=sys.stderr,
                )
            # Chdir for the duration of the call — env.py and some
            # migrations resolve relative paths against CWD.
            previous_cwd = Path.cwd()
            try:
                os.chdir(package_root)
                command.upgrade(cfg, "head")
            finally:
                os.chdir(previous_cwd)

        # Cognee's alembic env.py calls ``asyncio.run(...)`` inside
        # ``run_migrations_online()`` — which raises RuntimeError if
        # there's already a running event loop in the current thread.
        # cognee.api.client invokes this entire function from inside its
        # async startup hook, so we offload the synchronous alembic
        # call to a worker thread where a fresh event loop is allowed.
        await _asyncio.to_thread(_do_upgrade)

        print("[run_upstream_cognee] cognee alembic migrations completed (in-process)")

    _inprocess_run_migrations._inprocess_patched = True  # type: ignore[attr-defined]
    _cog_mig.run_migrations = _inprocess_run_migrations
    print(
        "[run_upstream_cognee] replaced cognee.run_migrations.run_migrations "
        "with in-process alembic runner"
    )

    # ── Diagnostic tracing for lifespan steps after migrations ──────
    # The user reported the startup hanging silently AFTER
    # ``[run_upstream_cognee] cognee alembic migrations completed
    # (in-process)`` was logged. To pinpoint which post-migration step
    # is the culprit (run_vector_migrations, get_default_user, or
    # FastAPI internals), wrap each of cognee's lifespan calls with a
    # short enter/exit print so we can see exactly where control is.
    _original_run_vector = getattr(_cog_mig, "run_vector_migrations", None)
    if _original_run_vector is not None and not getattr(
        _original_run_vector, "_traced", False
    ):
        async def _traced_run_vector_migrations() -> Any:
            print("[run_upstream_cognee] >> run_vector_migrations() starting")
            try:
                result = await _original_run_vector()
                print(
                    "[run_upstream_cognee] << run_vector_migrations() returned "
                    f"({type(result).__name__})"
                )
                return result
            except Exception as exc:
                print(
                    f"[run_upstream_cognee] !! run_vector_migrations() "
                    f"raised: {exc.__class__.__name__}: {exc}"
                )
                raise

        _traced_run_vector_migrations._traced = True  # type: ignore[attr-defined]
        _cog_mig.run_vector_migrations = _traced_run_vector_migrations

    # Also trace run_startup_migrations so we can see the gap between
    # run_migrations() returning and run_vector_migrations() starting.
    _original_run_startup = getattr(_cog_mig, "run_startup_migrations", None)
    if _original_run_startup is not None and not getattr(
        _original_run_startup, "_traced", False
    ):
        async def _traced_run_startup_migrations() -> Any:
            print("[run_upstream_cognee] >> run_startup_migrations() starting")
            try:
                result = await _original_run_startup()
                print(
                    "[run_upstream_cognee] << run_startup_migrations() returned"
                )
                return result
            except Exception as exc:
                print(
                    f"[run_upstream_cognee] !! run_startup_migrations() "
                    f"raised: {exc.__class__.__name__}: {exc}"
                )
                raise

        _traced_run_startup_migrations._traced = True  # type: ignore[attr-defined]
        _cog_mig.run_startup_migrations = _traced_run_startup_migrations

    # And the very next call after run_startup_migrations: get_default_user.
    # NB: cognee.api.client imports this via:
    #     from cognee.modules.users.methods import get_default_user
    # which reads the FUNCTION attribute on the package (not the
    # submodule of the same name). We patch the package attribute so
    # that import sees our traced wrapper.
    try:
        import cognee.modules.users.methods as _users_methods_pkg  # type: ignore[import-not-found]
    except ImportError:
        _users_methods_pkg = None  # type: ignore[assignment]

    if _users_methods_pkg is not None and not getattr(
        _users_methods_pkg.get_default_user, "_traced", False
    ):
        _original_gdu = _users_methods_pkg.get_default_user

        async def _traced_get_default_user() -> Any:
            print("[run_upstream_cognee] >> get_default_user() starting", flush=True)
            try:
                result = await _original_gdu()
                print(
                    "[run_upstream_cognee] << get_default_user() returned "
                    f"({getattr(result, 'email', '<no email>')})",
                    flush=True,
                )
                # If we never see the next uvicorn line ("Application
                # startup complete"), the issue is either the cognee
                # logger.info("Backend server has started") that runs
                # AFTER us in the lifespan, or stdout buffering of
                # uvicorn's own output. We can't put a print after
                # ``yield`` from here, but we CAN confirm the lifespan
                # is about to yield by printing right before returning
                # from this last awaited call.
                print(
                    "[run_upstream_cognee] (lifespan should now run "
                    "logger.info('Backend server has started') and yield)",
                    flush=True,
                )
                return result
            except Exception as exc:
                print(
                    f"[run_upstream_cognee] !! get_default_user() "
                    f"raised: {exc.__class__.__name__}: {exc}",
                    flush=True,
                )
                raise

        _traced_get_default_user._traced = True  # type: ignore[attr-defined]
        _users_methods_pkg.get_default_user = _traced_get_default_user

    print(
        "[run_upstream_cognee] installed lifespan tracing (run_startup_migrations / "
        "run_vector_migrations / get_default_user)"
    )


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
    _embed_debug = os.getenv("EMBED_DEBUG_LOG", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )

    async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
        if "dimensions" in kwargs:
            kwargs.pop("dimensions", None)
        if _embed_debug:
            # Log the EXACT payload that reaches the proxy (post dimensions
            # strip), so a WORKING and a FAILING machine can be diffed for
            # the `#/embedding_types` error. api_key is never logged.
            _inp = kwargs.get("input")
            _preview = _inp
            if isinstance(_inp, list):
                _preview = f"<list len={len(_inp)}> first={repr(_inp[0])[:80] if _inp else None}"
            elif isinstance(_inp, str):
                _preview = repr(_inp[:80])
            _safe = {
                k: v
                for k, v in kwargs.items()
                if k not in ("api_key", "input", "messages")
            }
            print(
                "[run_upstream_cognee/EMBED_DEBUG] aembedding kwargs="
                f"{_safe} has_dimensions={'dimensions' in kwargs} "
                f"input={_preview}",
                file=sys.stderr,
                flush=True,
            )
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
    # Bedrock Cohere requires `embedding_types` as a JSON ARRAY. The central
    # LiteLLM proxy intermittently emits it as a bare STRING ("float"), which
    # Bedrock rejects: "Malformed input request: #/embedding_types: expected
    # type: JSONArray, found: String". We don't own the proxy, so we send the
    # param explicitly as a proper array; if the proxy honors a client-supplied
    # value it forwards the array instead of generating the broken string.
    # Toggle off with EMBED_FORCE_FLOAT_TYPES=false. Safe either way: with
    # LITELLM_DROP_PARAMS=True an unsupported param is silently dropped.
    _force_float_types = os.getenv(
        "EMBED_FORCE_FLOAT_TYPES", "true"
    ).strip().lower() in ("1", "true", "yes", "on")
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
            # Clip whichever slot actually carries the input. cognee uses
            # input= today, but litellm also accepts texts= or a positional
            # first arg. Cover all three so an oversized string can never
            # reach Bedrock's hard 2048-char Cohere wall ("Malformed input
            # request: #/texts/N: expected maxLength: 2048").
            clipped = False
            for key in ("input", "texts"):
                if key in kwargs:
                    kwargs[key] = _truncate_inputs(kwargs[key])
                    clipped = True
            if not clipped and args:
                args = (_truncate_inputs(args[0]),) + tuple(args[1:])
            # Let the model truncate at the true token boundary too.
            kwargs.setdefault("truncate", "END")
            if _force_float_types:
                kwargs.setdefault("embedding_types", ["float"])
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
        f"(max_chars={max_chars}, truncate=END, "
        f"embedding_types={'[float]' if _force_float_types else 'off'}) "
        f"on litellm.aembedding"
    )


def _apply_embedding_concurrency_limit_patch() -> None:
    """Serialize (or cap) concurrent embedding calls to the LiteLLM proxy.

    Symptom this fixes
    ------------------
    During ``cognify`` the indexing stage fans out embedding work with
    ``asyncio.Semaphore(4)`` (see cognee's
    ``tasks/storage/index_data_points.py``), firing up to 4 simultaneous
    ``litellm.aembedding`` HTTP calls at the shared proxy. Under that
    parallelism the proxy intermittently stalls, and each in-flight call
    is wrapped by cognee in a 30s ``asyncio.wait_for``; the stalled ones
    blow the timeout and surface as::

        EmbeddingException: Embedding request timed out.
        Check EMBEDDING_ENDPOINT connectivity. (Status code: 422)

    The ``422`` is just the default status on cognee's exception class —
    not a real HTTP code. The true cause is the client-side
    ``asyncio.TimeoutError`` from concurrent overload. Identical inputs
    sent *sequentially* return in ~1-9s every time.

    What this does
    --------------
    Wraps ``litellm.aembedding`` with a process-wide ``asyncio.Semaphore``
    so at most ``EMBEDDING_MAX_CONCURRENCY`` (default 3) embedding calls hit
    the proxy at once, regardless of how many tasks cognee schedules. This
    caps load on the shared proxy while leaving cognee's own batching
    untouched. Pair it with the request-timeout patch below: a bounded queue
    drains in waves that finish inside the larger per-attempt timeout. Set to
    1 to fully serialize (only safe with a generously raised timeout, since a
    deep serialized queue can itself outlast the per-attempt timeout).

    Must run AFTER the dimensions-strip and cohere-truncation patches so it
    chains on top of them (its semaphore wraps the whole call).

    Tuning / removal
    ----------------
    Raise throughput with ``EMBEDDING_MAX_CONCURRENCY=2`` once the proxy is
    confirmed to tolerate it. Delete this function (and its ``main()`` call)
    if the proxy is later sized to handle cognee's native fan-out.
    """
    import asyncio

    try:
        import litellm  # type: ignore
    except ImportError:
        print(
            "[run_upstream_cognee] litellm not importable — skipping "
            "embedding concurrency-limit patch",
            file=sys.stderr,
        )
        return

    if getattr(litellm.aembedding, "_concurrency_limit_patched", False):
        return

    try:
        max_concurrency = int(os.getenv("EMBEDDING_MAX_CONCURRENCY", "3"))
    except ValueError:
        max_concurrency = 3
    if max_concurrency < 1:
        max_concurrency = 1

    _original_aembedding = litellm.aembedding
    # Lazily create the semaphore on first use so it binds to the running
    # event loop (avoids "bound to a different loop" issues across loops).
    _sem_holder: dict[str, "asyncio.Semaphore"] = {}

    def _get_semaphore() -> "asyncio.Semaphore":
        sem = _sem_holder.get("sem")
        if sem is None:
            sem = asyncio.Semaphore(max_concurrency)
            _sem_holder["sem"] = sem
        return sem

    async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
        async with _get_semaphore():
            return await _original_aembedding(*args, **kwargs)

    _patched_aembedding._concurrency_limit_patched = True  # type: ignore[attr-defined]
    # Preserve prior markers so re-running earlier patches stays a no-op.
    _patched_aembedding._cohere_truncate_patched = getattr(  # type: ignore[attr-defined]
        _original_aembedding, "_cohere_truncate_patched", False
    )
    _patched_aembedding._dim_strip_patched = getattr(  # type: ignore[attr-defined]
        _original_aembedding, "_dim_strip_patched", False
    )
    _patched_aembedding.__wrapped__ = _original_aembedding  # type: ignore[attr-defined]

    litellm.aembedding = _patched_aembedding
    print(
        f"[run_upstream_cognee] applied embedding concurrency-limit patch "
        f"(max_concurrency={max_concurrency}) on litellm.aembedding"
    )


def _apply_embedding_request_timeout_patch() -> None:
    """Raise cognee's hardcoded 30s per-attempt embedding timeout.

    Symptom this fixes
    ------------------
    ``LiteLLMEmbeddingEngine.embed_text`` wraps every embedding call in::

        await asyncio.wait_for(litellm.aembedding(**kwargs), timeout=30.0)

    That 30s timer starts the instant the coroutine is created — *including*
    any time it spends queued behind our concurrency semaphore or behind
    cognee's own ``Semaphore(4)``. During ``cognify`` the indexer fans out
    many embedding tasks at once; the ones waiting their turn burn their 30s
    in the queue and fail with::

        EmbeddingException: Embedding request timed out. (Status code: 422)

    even though the endpoint is healthy (you can see successful upserts
    interleaved with the timeouts). The ``422`` is just the default status on
    cognee's exception class, not a real HTTP code.

    What this does
    --------------
    Replaces the *module-local* ``asyncio`` reference inside
    ``LiteLLMEmbeddingEngine`` with a thin proxy whose ``wait_for`` floors the
    timeout to ``EMBEDDING_REQUEST_TIMEOUT`` (default 180s). Every other
    ``asyncio`` attribute (gather, TimeoutError, sleep, ...) delegates to the
    real module, and no other module's ``asyncio`` is touched.

    Must run AFTER the concurrency-limit patch. Tune with
    ``EMBEDDING_REQUEST_TIMEOUT``; remove this function once cognee exposes the
    per-attempt timeout as configuration.
    """
    import asyncio

    try:
        from cognee.infrastructure.databases.vector.embeddings import (  # type: ignore
            LiteLLMEmbeddingEngine as _engine_mod,
        )
    except Exception as exc:  # noqa: BLE001
        print(
            f"[run_upstream_cognee] could not import LiteLLMEmbeddingEngine — "
            f"skipping embedding request-timeout patch ({exc})",
            file=sys.stderr,
        )
        return

    if getattr(_engine_mod, "_embed_timeout_patched", False):
        return

    try:
        min_timeout = float(os.getenv("EMBEDDING_REQUEST_TIMEOUT", "180"))
    except ValueError:
        min_timeout = 180.0

    _real_asyncio = asyncio
    _orig_wait_for = asyncio.wait_for

    class _AsyncioTimeoutProxy:
        """Delegates to asyncio but floors embed_text's per-attempt timeout."""

        def __getattr__(self, name: str) -> Any:
            return getattr(_real_asyncio, name)

        async def wait_for(self, aw: Any, timeout: Any = None) -> Any:
            if timeout is not None and timeout < min_timeout:
                timeout = min_timeout
            return await _orig_wait_for(aw, timeout)

    _engine_mod.asyncio = _AsyncioTimeoutProxy()  # type: ignore[attr-defined]
    _engine_mod._embed_timeout_patched = True  # type: ignore[attr-defined]
    print(
        f"[run_upstream_cognee] applied embedding request-timeout patch "
        f"(min per-attempt timeout={min_timeout:.0f}s) on "
        f"LiteLLMEmbeddingEngine.embed_text"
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


def _mount_code_wrapper_endpoints(app: Any) -> None:
    """Mount the structural code-graph wrapper router onto the cognee app.

    Enterprise-Memory (and any sibling) stays SDK-free: it clones +
    tree-sitter-parses repos itself and POSTs node/edge JSON to
    ``/api/v1/code/datapoints``, which this process turns into cognee
    ``DataPoint``s via ``add_data_points``. The wrapper lives in the
    ``upstream_ext`` package next to this launcher (this script's
    directory is on ``sys.path`` when run directly), so it can import the
    cognee SDK from the active venv.

    A mount failure is logged but NON-fatal — the core cognee endpoints
    still serve, and the operator sees exactly why the code endpoints are
    missing.
    """
    try:
        from upstream_ext.code_router import router as _code_router
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] WARNING: could not mount code wrapper "
            f"endpoints ({type(exc).__name__}: {exc}). /api/v1/code/* will "
            "be unavailable; structural code-graph ingestion is disabled.",
            flush=True,
        )
        return
    app.include_router(_code_router)
    print(
        "[run_upstream_cognee] mounted structural code-graph wrapper at "
        "/api/v1/code/* (add_data_points + summarize_code over HTTP)",
        flush=True,
    )

    # Chunk-export wrapper (SDK-free semantic near-duplicate detection in EM).
    # Mounted independently so a failure here doesn't disable /api/v1/code/*.
    try:
        from upstream_ext.chunks_router import router as _chunks_router
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] WARNING: could not mount chunks wrapper "
            f"endpoints ({type(exc).__name__}: {exc}). /api/v1/chunks/* will "
            "be unavailable; semantic near-duplicate detection is disabled.",
            flush=True,
        )
    else:
        app.include_router(_chunks_router)
        print(
            "[run_upstream_cognee] mounted chunk near-duplicate wrapper at "
            "/api/v1/chunks/duplicates (server-side cosine clustering over HTTP)",
            flush=True,
        )

    # Document structure-aware routed cognify (per-document vector vs vector+graph).
    # Independent mount so a failure here doesn't disable the other wrappers.
    try:
        from upstream_ext.cognify_router import router as _cognify_router
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] WARNING: could not mount routed-cognify wrapper "
            f"endpoints ({type(exc).__name__}: {exc}). /api/v1/cognify/routed will "
            "be unavailable; EM falls back to plain /api/v1/cognify.",
            flush=True,
        )
    else:
        app.include_router(_cognify_router)
        print(
            "[run_upstream_cognee] mounted routed-cognify wrapper at "
            "/api/v1/cognify/routed (per-document vector vs vector+graph routing)",
            flush=True,
        )

    # Dataset-level routing: sample a dataset's document text so EM can classify
    # a subset and decide ONE store_type for the whole dataset. Independent mount.
    try:
        from upstream_ext.dataset_sample import router as _sample_router
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] WARNING: could not mount dataset-sample wrapper "
            f"endpoints ({type(exc).__name__}: {exc}). /api/v1/datasets/sample_text "
            "will be unavailable; EM dataset-mode cognify falls back to the default "
            "store_type.",
            flush=True,
        )
    else:
        app.include_router(_sample_router)
        print(
            "[run_upstream_cognee] mounted dataset-sample wrapper at "
            "/api/v1/datasets/sample_text (dataset-level store routing)",
            flush=True,
        )

    # Per-document delete: remove one file's vectors + graph nodes/edges from a
    # dataset via Cognee-native delete_data (soft). Independent mount so a failure
    # here doesn't disable the other wrappers.
    try:
        from upstream_ext.data_delete_router import router as _data_delete_router
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] WARNING: could not mount data-delete wrapper "
            f"endpoints ({type(exc).__name__}: {exc}). /api/v1/data/delete will "
            "be unavailable; EM per-file delete falls back to whole-dataset only.",
            flush=True,
        )
    else:
        app.include_router(_data_delete_router)
        print(
            "[run_upstream_cognee] mounted data-delete wrapper at "
            "/api/v1/data/delete (per-document vector + graph delete via delete_data)",
            flush=True,
        )


def _apply_docling_document_loader_patch() -> None:
    """Route *document* formats through Docling; leave everything else on
    cognee's native loader classification.

    cognee already classifies each file and picks a loader itself
    (``LoaderEngine.get_loader`` matches extension + sniffed MIME against
    every loader's ``can_handle`` in ``default_loader_priority`` order).
    By default PDFs go to ``PyPdfLoader``, office docs to
    ``UnstructuredLoader``, and ``DoclingLoader`` is only a last-resort
    fallback. We do NOT add per-type dispatch logic — we only want
    Docling's layout-aware conversion for *document* formats
    (``COGNEE_DOCLING_EXTENSIONS``), while CSV/images/audio/text keep
    using their specialized loaders exactly as cognee chooses them.

    Mechanics: we WRAP ``LoaderEngine.get_loader`` so that, for a file
    whose extension is in the allow-list, we return the registered
    ``docling_loader`` (when it can handle the file); for every other
    extension — and for any call that passes explicit ``preferred_loaders``
    — we defer to cognee's stock selection unchanged. The default loader
    priority is left untouched, so Docling still also serves as the
    last-resort fallback for unknown types.

    Disable by setting ``COGNEE_DOCLING_EXTENSIONS`` empty. Idempotent via
    a marker attribute on the wrapped ``get_loader``.
    """
    raw = os.getenv(
        "COGNEE_DOCLING_EXTENSIONS",
        "pdf,doc,docx,ppt,pptx,xls,xlsx,odt,odp,ods",
    ).strip()
    if not raw:
        print(
            "[run_upstream_cognee] COGNEE_DOCLING_EXTENSIONS empty — leaving "
            "cognee's native loader selection unchanged."
        )
        return

    doc_exts = {e.strip().lower().lstrip(".") for e in raw.split(",") if e.strip()}
    if not doc_exts:
        return

    try:
        import cognee.infrastructure.loaders.LoaderEngine as _le_mod
        from cognee.infrastructure.loaders.get_loader_engine import (
            get_loader_engine,
        )
        from cognee.infrastructure.loaders.supported_loaders import (
            supported_loaders,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee loader engine — "
            f"is the cognee venv active? {exc}",
            file=sys.stderr,
        )
        raise

    # Warn loudly if docling isn't registered (e.g. not installed): the
    # wrapper would then silently defer every file to the defaults.
    if "docling_loader" not in supported_loaders:
        print(
            "[run_upstream_cognee] WARNING: docling_loader is NOT registered. "
            "Run `pip install 'cognee[docling]'` in the cognee venv. Leaving "
            "cognee's native loader selection unchanged.",
            file=sys.stderr,
        )
        return

    LoaderEngine = _le_mod.LoaderEngine
    if getattr(LoaderEngine.get_loader, "_docling_doc_patched", False):
        return

    from pathlib import Path

    _original_get_loader = LoaderEngine.get_loader

    def _patched_get_loader(
        self: Any,
        file_path: str,
        preferred_loaders: Any = None,
    ) -> Any:
        # Honour an explicit per-call preferred_loaders override untouched.
        if not preferred_loaders:
            ext = Path(file_path).suffix.lstrip(".").lower()
            if ext in doc_exts:
                docling = self._loaders.get("docling_loader")
                # DoclingLoader.can_handle keys off the extension only, so
                # the empty mime_type is fine here.
                if docling is not None and docling.can_handle(
                    extension=ext, mime_type=""
                ):
                    return docling
        return _original_get_loader(self, file_path, preferred_loaders)

    _patched_get_loader._docling_doc_patched = True  # type: ignore[attr-defined]
    _patched_get_loader.__wrapped__ = _original_get_loader  # type: ignore[attr-defined]
    LoaderEngine.get_loader = _patched_get_loader  # type: ignore[method-assign]

    # Drop any engine built before the wrapper was installed.
    try:
        get_loader_engine.cache_clear()
    except AttributeError:
        pass

    print(
        "[run_upstream_cognee] applied docling-document loader patch: "
        f"extensions={sorted(doc_exts)} → docling_loader "
        "(all other types use cognee's native loader selection)"
    )


def _apply_s3_temp_file_windows_patch() -> None:
    """Fix PermissionError [Errno 13] when ingesting s3:// files on Windows.

    cognee's ``data_item_to_text_file`` pulls an ``s3://`` data item into a
    ``NamedTemporaryFile`` and then hands ``temp_file.name`` to the loader
    (Docling etc.) to RE-OPEN. On Windows a ``NamedTemporaryFile`` holds an
    EXCLUSIVE lock on its handle for its whole ``with`` block, so the loader's
    ``open(name, "rb")`` fails with ``PermissionError [Errno 13]`` and the
    entire ``add_pipeline`` errors (``PipelineRunFailedError``). This only bites
    when ``STORAGE_BACKEND=s3`` (upstream files live in MinIO/S3, so every
    ingest takes the pull-to-temp path); local-disk storage never hits it.

    We replace ``data_item_to_text_file`` with a byte-for-byte equivalent whose
    s3 branch uses ``delete=False`` + an explicit ``close()`` to release the
    Windows lock BEFORE the loader re-opens the file, then removes the temp file
    in ``finally``. The ``file://`` and absolute-path branches are unchanged.

    Mechanics: ``ingest_data`` imported the name directly
    (``from .data_item_to_text_file import data_item_to_text_file``), so we
    rebind the reference on BOTH the source module and ``ingest_data``.
    Idempotent via a marker attribute. Harmless when storage is local.
    """
    import os as _os
    import tempfile as _tempfile
    from pathlib import Path as _Path
    from urllib.parse import urlparse as _urlparse

    try:
        import cognee.tasks.ingestion.data_item_to_text_file as _ditf_mod
        import cognee.tasks.ingestion.ingest_data as _ingest_mod
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee ingestion modules — "
            f"is the cognee venv active? {exc}",
            file=sys.stderr,
        )
        raise

    if getattr(_ditf_mod.data_item_to_text_file, "_s3_tempfile_win_patched", False):
        return

    # Reuse the module's own helpers so the patch stays in lock-step with cognee.
    _pull_from_s3 = _ditf_mod.pull_from_s3
    _get_loader_engine = _ditf_mod.get_loader_engine
    _IngestionError = _ditf_mod.IngestionError
    _settings = _ditf_mod.settings

    async def _patched_data_item_to_text_file(
        data_item_path: Any,
        preferred_loaders: Any = None,
    ) -> Any:
        if isinstance(data_item_path, str):
            parsed_url = _urlparse(data_item_path)

            # data is s3 file path — Windows-safe temp handling.
            if parsed_url.scheme == "s3":
                path_info = _Path(parsed_url.path)
                temp_file = _tempfile.NamedTemporaryFile(
                    mode="wb", suffix=path_info.suffix, delete=False
                )
                try:
                    await _pull_from_s3(data_item_path, temp_file)
                    temp_file.flush()
                    temp_file.close()  # release the Windows lock before re-open
                    loader = _get_loader_engine()
                    return (
                        await loader.load_file(temp_file.name, preferred_loaders),
                        loader.get_loader(temp_file.name, preferred_loaders),
                    )
                finally:
                    try:
                        temp_file.close()
                    except OSError:
                        pass
                    try:
                        _os.unlink(temp_file.name)
                    except OSError:
                        pass

            # data is local file path
            elif parsed_url.scheme == "file":
                if _settings.accept_local_file_path:
                    loader = _get_loader_engine()
                    return (
                        await loader.load_file(data_item_path, preferred_loaders),
                        loader.get_loader(data_item_path, preferred_loaders),
                    )
                raise _IngestionError(message="Local files are not accepted.")

            # data is an absolute file path (Unix /path or Windows C:\path)
            elif data_item_path.startswith("/") or (
                _os.name == "nt" and len(data_item_path) > 1 and data_item_path[1] == ":"
            ):
                if _settings.accept_local_file_path:
                    loader = _get_loader_engine()
                    return (
                        await loader.load_file(data_item_path, preferred_loaders),
                        loader.get_loader(data_item_path, preferred_loaders),
                    )
                raise _IngestionError(message="Local files are not accepted.")

        raise _IngestionError(message=f"Data type not supported: {type(data_item_path)}")

    _patched_data_item_to_text_file._s3_tempfile_win_patched = True  # type: ignore[attr-defined]
    _patched_data_item_to_text_file.__wrapped__ = (  # type: ignore[attr-defined]
        _ditf_mod.data_item_to_text_file
    )

    # Rebind on the source module AND on ingest_data (imported the name directly).
    _ditf_mod.data_item_to_text_file = _patched_data_item_to_text_file
    _ingest_mod.data_item_to_text_file = _patched_data_item_to_text_file

    print(
        "[run_upstream_cognee] applied s3 temp-file Windows patch: "
        "data_item_to_text_file closes the temp file before the loader re-opens "
        "it (fixes PermissionError [Errno 13] on s3:// ingest on Windows)."
    )


def _apply_milvus_vector_adapter_patch() -> None:
    """Register the vendored Milvus adapter so ``VECTOR_DB_PROVIDER=milvus`` works.

    cognee 1.1's ``create_vector_engine`` only knows LanceDB / PGVector /
    ChromaDB / Neptune natively; every other store is a *community adapter*
    registered into the ``supported_databases`` dict (which the factory
    checks BEFORE its built-in branches). The published
    ``cognee-community-vector-adapter-milvus`` package can't be installed
    here (it hard-pins ``cognee==0.5.5`` and caps Python at 3.13), so we
    ship the adapter in ``upstream_ext/milvus_adapter.py`` and register it
    ourselves.

    No-op unless ``VECTOR_DB_PROVIDER`` is ``milvus`` — so a LanceDB /
    PGVector deployment pays nothing. Must run before the first
    ``create_vector_engine`` call (i.e. before any add/cognify/search),
    which startup easily satisfies. Idempotent: ``use_vector_adapter`` just
    overwrites the registry entry.
    """
    if os.getenv("VECTOR_DB_PROVIDER", "").strip().lower() != "milvus":
        return

    try:
        from cognee.infrastructure.databases.vector.use_vector_adapter import (
            use_vector_adapter,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee use_vector_adapter "
            f"({exc}); cannot register Milvus adapter.",
            file=sys.stderr,
        )
        return

    # MILVUS_TRANSPORT picks how we talk to the SAME server:
    #   grpc (default) -> pymilvus, for cloud / prod (incl. Zilliz over TLS).
    #   rest           -> httpx against /v2/vectordb/*, for local testing via
    #                     an HTTP-only path (e.g. a Dev Tunnels web URL) where
    #                     gRPC can't traverse the relay.
    transport = os.getenv("MILVUS_TRANSPORT", "grpc").strip().lower()

    if transport == "rest":
        try:
            from upstream_ext.milvus_rest_adapter import MilvusRestAdapter as _Adapter
        except ImportError as exc:
            print(
                "[run_upstream_cognee] MILVUS_TRANSPORT=rest but the REST Milvus "
                f"adapter could not be imported ({exc}). httpx ships with cognee, "
                "so this usually means a syntax/import error in the module.",
                file=sys.stderr,
            )
            return
        adapter_path = "upstream_ext.milvus_rest_adapter.MilvusRestAdapter"
    else:
        try:
            from upstream_ext.milvus_adapter import MilvusAdapter as _Adapter
        except ImportError as exc:
            print(
                "[run_upstream_cognee] VECTOR_DB_PROVIDER=milvus (transport=grpc) "
                f"but the Milvus adapter could not be imported ({exc}). Install "
                "pymilvus in the cognee venv: pip install 'pymilvus>=2.5.0,<3'. "
                "Cognee will fail to build a vector engine until this is fixed.",
                file=sys.stderr,
            )
            return
        adapter_path = "upstream_ext.milvus_adapter.MilvusAdapter"

    use_vector_adapter("milvus", _Adapter)
    print(
        f"[run_upstream_cognee] registered Milvus vector adapter "
        f"(VECTOR_DB_PROVIDER=milvus, MILVUS_TRANSPORT={transport} -> {adapter_path})"
    )


_RAG_NODE_NAME_CTX: "contextvars.ContextVar[Any]" = contextvars.ContextVar(
    "_em_rag_node_name", default=None
)
_RAG_NODE_NAME_OP_CTX: "contextvars.ContextVar[str]" = contextvars.ContextVar(
    "_em_rag_node_name_op", default="OR"
)


def _apply_retriever_node_name_patch() -> None:
    """Make RAG_COMPLETION / CHUNKS honour the ``node_name`` (app_id) filter.

    Upstream cognee only threads ``node_name`` into the graph-based retrievers
    (GRAPH_COMPLETION & variants, TEMPORAL). ``CompletionRetriever``
    (RAG_COMPLETION) and ``ChunksRetriever`` (CHUNKS) call
    ``vector_engine.search("DocumentChunk_text", ...)`` WITHOUT ``node_name``,
    so they always span every app that shares a dataset — a multi-tenant leak
    (e.g. an ``app_id=AIG`` query returning another app's chunks).

    DocumentChunks already carry ``belongs_to_set`` (classify_documents ->
    extract_chunks_from_documents inherits the NodeSet from the document) and
    our Milvus adapter's ``search`` applies an
    ``array_contains_any/all(belongs_to_set, ...)`` filter when given
    ``node_name``.

    Mechanism: rather than depend on the retriever factory (which drops
    ``node_name`` for these two types and is awkward to re-bind), we stash the
    active ``node_name`` in a ContextVar at the top of the public
    ``cognee.api.v1.search.search`` call. asyncio.gather copies the context into
    the per-dataset search Tasks, so the patched ``get_retrieved_objects`` (read
    side) sees it and forwards it to the vector search. No-op when no app filter
    is supplied. Idempotent. Best-effort: any import error leaves upstream
    behaviour intact.
    """
    try:
        from cognee.modules.retrieval.completion_retriever import CompletionRetriever
        from cognee.modules.retrieval.chunks_retriever import ChunksRetriever
        from cognee.modules.retrieval.exceptions.exceptions import NoDataError
        from cognee.infrastructure.databases.vector.exceptions import (
            CollectionNotFoundError,
        )
        from cognee.infrastructure.databases.vector import get_vector_engine
        from cognee.infrastructure.databases.unified import get_unified_engine
        import cognee.api.v1.search as _search_pkg
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] retriever node_name patch skipped ({exc})",
            file=sys.stderr,
        )
        return

    if getattr(CompletionRetriever, "_node_name_patched", False):
        return

    def _active_node_name_kwargs() -> dict:
        node_name = _RAG_NODE_NAME_CTX.get()
        if not node_name:
            return {}
        return {
            "node_name": node_name,
            "node_name_filter_operator": _RAG_NODE_NAME_OP_CTX.get() or "OR",
        }

    async def _completion_get_retrieved_objects(self: Any, query: str) -> Any:
        vector_engine = get_vector_engine()
        nn_kwargs = _active_node_name_kwargs()
        try:
            return await vector_engine.search(
                "DocumentChunk_text",
                query,
                limit=self.top_k,
                include_payload=True,
                **nn_kwargs,
            )
        except CollectionNotFoundError as error:
            raise NoDataError(
                "No data found in the system, please add data first."
            ) from error

    async def _chunks_get_retrieved_objects(self: Any, query: str) -> Any:
        unified = await get_unified_engine()
        vector_engine = unified.vector
        nn_kwargs = _active_node_name_kwargs()
        try:
            return await vector_engine.search(
                "DocumentChunk_text",
                query,
                limit=self.top_k,
                include_payload=True,
                **nn_kwargs,
            )
        except CollectionNotFoundError as error:
            raise NoDataError(
                "No data found in the system, please add data first."
            ) from error

    CompletionRetriever.get_retrieved_objects = _completion_get_retrieved_objects
    ChunksRetriever.get_retrieved_objects = _chunks_get_retrieved_objects

    # Set the ContextVar at the public search entrypoint. The search router
    # imports this symbol at call time (``from cognee.api.v1.search import
    # search``), so rebinding the package attribute is picked up.
    _orig_search = _search_pkg.search

    async def _patched_search(*args: Any, **kwargs: Any) -> Any:
        node_name = kwargs.get("node_name")
        op = kwargs.get("node_name_filter_operator", "OR")
        token = _RAG_NODE_NAME_CTX.set(node_name)
        token_op = _RAG_NODE_NAME_OP_CTX.set(op or "OR")
        try:
            return await _orig_search(*args, **kwargs)
        finally:
            _RAG_NODE_NAME_CTX.reset(token)
            _RAG_NODE_NAME_OP_CTX.reset(token_op)

    _patched_search._node_name_patched = True  # type: ignore[attr-defined]
    _search_pkg.search = _patched_search

    CompletionRetriever._node_name_patched = True  # type: ignore[attr-defined]
    ChunksRetriever._node_name_patched = True  # type: ignore[attr-defined]
    print(
        "[run_upstream_cognee] patched RAG_COMPLETION/CHUNKS retrievers to honour "
        "node_name (app_id) filtering via belongs_to_set (ContextVar)"
    )


_SEARCH_SESSION_ID_CTX: "contextvars.ContextVar[Any]" = contextvars.ContextVar(
    "_em_search_session_id", default=None
)


def _ensure_search_session_id_dto() -> bool:
    """Add an optional ``session_id`` field to cognee's ``SearchPayloadDTO``.

    CRITICAL TIMING: this MUST run BEFORE the cognee FastAPI app is built (i.e.
    before ``import cognee.api.client``). FastAPI compiles the request-body
    validator (and OpenAPI schema) for ``SearchPayloadDTO`` when
    ``get_search_router()`` runs during app construction. Mutating the DTO AFTER
    that point does NOT affect the live route — the body validator is already
    snapshotted — so an incoming ``session_id`` is silently dropped
    (``extra='ignore'``) and every search falls back to ``default_session``.
    Adding the field up-front makes FastAPI build the validator WITH it; cognee's
    DTO uses ``populate_by_name=True`` so EM's snake_case ``session_id`` is
    accepted by field name (the camelCase ``sessionId`` alias also works).

    Idempotent and best-effort: returns True if the field is present afterwards.
    """
    from typing import Optional

    try:
        import cognee.api.v1.search.routers.get_search_router as _gsr
        from pydantic.fields import FieldInfo
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] session_id DTO patch skipped ({exc})",
            file=sys.stderr,
        )
        return False

    DTO = getattr(_gsr, "SearchPayloadDTO", None)
    if DTO is None or not hasattr(DTO, "model_fields"):
        print(
            "[run_upstream_cognee] SearchPayloadDTO not found / not a pydantic v2 "
            "model — session_id DTO patch skipped",
            file=sys.stderr,
        )
        return False

    if "session_id" in DTO.model_fields:
        return True

    try:
        DTO.model_fields["session_id"] = FieldInfo(
            annotation=Optional[str], default=None
        )
        if hasattr(DTO, "__annotations__"):
            DTO.__annotations__["session_id"] = Optional[str]
        DTO.model_rebuild(force=True)
        print("[run_upstream_cognee] added optional session_id field to SearchPayloadDTO")
        return True
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] could not add session_id to SearchPayloadDTO "
            f"({exc}) — session_id DTO patch skipped",
            file=sys.stderr,
        )
        return False


def _register_search_session_id_middleware(app: Any) -> None:
    """Capture ``session_id`` from the raw ``POST /api/v1/search`` body.

    This is the ROBUST path and does NOT depend on the ``SearchPayloadDTO``
    field surviving FastAPI's body-validation snapshot (which is sensitive to
    patch/import ordering — if anything builds the app before
    ``_ensure_search_session_id_dto`` runs, the field is dropped and every
    search collapses to ``default_session``).

    A pure-ASGI middleware reads (and replays) the request body, extracts
    ``session_id`` / ``sessionId``, and sets ``_SEARCH_SESSION_ID_CTX`` for the
    duration of the request. Because it runs in the SAME task/context as the
    endpoint (no ``BaseHTTPMiddleware`` task hop), the ContextVar propagates to
    the wrapped ``cognee.search`` call (and ``asyncio.gather`` copies the
    context into per-dataset child tasks). Idempotent and best-effort.
    """
    if getattr(app, "_session_id_mw_added", False):
        return

    import json as _json

    class _SessionIdCaptureMiddleware:
        def __init__(self, inner: Any) -> None:
            self.inner = inner

        async def __call__(self, scope: Any, receive: Any, send: Any) -> Any:
            if (
                scope.get("type") != "http"
                or scope.get("method") != "POST"
                or scope.get("path") != "/api/v1/search"
            ):
                await self.inner(scope, receive, send)
                return

            # Buffer the full body so we can both parse it and replay it for
            # the downstream endpoint (which reads the body again).
            chunks: list[bytes] = []
            while True:
                message = await receive()
                if message.get("type") == "http.request":
                    chunks.append(message.get("body", b"") or b"")
                    if not message.get("more_body", False):
                        break
                elif message.get("type") == "http.disconnect":
                    break
            body = b"".join(chunks)

            sid: Any = None
            try:
                if body:
                    data = _json.loads(body)
                    if isinstance(data, dict):
                        raw = data.get("session_id") or data.get("sessionId")
                        if isinstance(raw, str) and raw.strip():
                            sid = raw.strip()
            except Exception:  # noqa: BLE001
                sid = None

            replayed = False

            async def _replay_receive() -> Any:
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return await receive()

            token = _SEARCH_SESSION_ID_CTX.set(sid)
            try:
                await self.inner(scope, _replay_receive, send)
            finally:
                _SEARCH_SESSION_ID_CTX.reset(token)

    try:
        app.add_middleware(_SessionIdCaptureMiddleware)
        app._session_id_mw_added = True  # type: ignore[attr-defined]
        print(
            "[run_upstream_cognee] registered session_id capture middleware for "
            "POST /api/v1/search"
        )
    except Exception as exc:  # noqa: BLE001
        print(
            f"[run_upstream_cognee] could not add session_id middleware ({exc}); "
            "relying on the DTO field instead",
            file=sys.stderr,
        )


def _apply_search_session_id_patch(app: Any) -> None:
    """Make ``POST /api/v1/search`` accept ``session_id`` and forward it to ``cognee.search``.

    Why the patch?
    ==============

    Stock cognee's ``SearchPayloadDTO`` (in
    ``cognee.api.v1.search.routers.get_search_router``) has NO ``session_id``
    field, and the HTTP search router never passes one to the SDK
    ``cognee.api.v1.search.search`` call. As a result, HTTP callers cannot
    use Cognee's session / short-term conversational memory even though the
    SDK ``search()`` fully supports ``session_id``. Pydantic drops the unknown
    field during body validation, so the value never reaches the handler.

    How the patch works
    ===================

    Three layers, all best-effort and idempotent:

      1. Add an optional ``session_id`` field to ``SearchPayloadDTO`` (so
         FastAPI stops dropping it during request-body validation).
      2. Wrap the ``POST /api/v1/search`` route's ``dependant.call`` to stash
         ``payload.session_id`` into a ContextVar for the duration of the
         request. FastAPI reads ``dependant.call`` at request time, so the
         already-compiled route handler picks up the wrapper.
      3. Wrap ``cognee.api.v1.search.search`` to inject the ContextVar's
         ``session_id`` when the caller did not pass one explicitly. The
         router imports this symbol at call time, and asyncio.gather copies
         the context into per-dataset child tasks, so the session id reaches
         the retrieval/completion path. This chains cleanly on top of the
         node_name wrapper installed by ``_apply_retriever_node_name_patch``.

    Operational requirement
    =======================

    Sessions require caching in the cognee process: set ``CACHING=true`` and
    a cache backend (``CACHE_BACKEND=fs`` for filesystem, or ``redis``) in the
    cognee ``.env``. Without caching the search still works but session memory
    silently no-ops.

    Any import / shape mismatch (e.g. a cognee version bump) is logged and
    leaves upstream behaviour unchanged.
    """
    # ── 0. ROBUST capture: ASGI middleware reads session_id from the raw body
    #       and sets the ContextVar, independent of the DTO field. This is what
    #       makes per-session memory actually work even if the DTO patch below
    #       loses the race with app construction.
    _register_search_session_id_middleware(app)

    # ── 1. Best-effort: also add session_id to the DTO so it appears in the
    #       OpenAPI schema and is parsed into ``payload.session_id``. NOT
    #       required for correctness (the middleware already captured it), so a
    #       failure here must NOT abort the SDK-injection step below.
    _ensure_search_session_id_dto()

    # ── 2. Wrap the POST /api/v1/search route to capture session_id ──
    try:
        from fastapi.routing import APIRoute
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] fastapi APIRoute not importable ({exc}) — "
            "route-level session_id capture skipped (middleware still active)",
            file=sys.stderr,
        )
        APIRoute = None  # type: ignore[assignment]

    target: Any = None
    if APIRoute is not None:
        for route in getattr(app, "routes", []):
            if (
                isinstance(route, APIRoute)
                and route.path == "/api/v1/search"
                and "POST" in (route.methods or set())
            ):
                target = route
                break

    if target is not None and not getattr(target.dependant.call, "_session_id_patched", False):
        _orig_call = target.dependant.call

        async def _call_with_session(*args: Any, **kwargs: Any) -> Any:
            payload = kwargs.get("payload")
            if payload is None:
                for a in args:
                    if type(a).__name__ == "SearchPayloadDTO":
                        payload = a
                        break
            session_id = getattr(payload, "session_id", None) if payload is not None else None
            # Only OVERRIDE the ContextVar when the parsed payload actually
            # carries a session_id — otherwise leave the value the middleware
            # already captured from the raw body (do not clobber it with None).
            if session_id:
                token = _SEARCH_SESSION_ID_CTX.set(session_id)
                try:
                    return await _orig_call(*args, **kwargs)
                finally:
                    _SEARCH_SESSION_ID_CTX.reset(token)
            return await _orig_call(*args, **kwargs)

        _call_with_session._session_id_patched = True  # type: ignore[attr-defined]
        target.dependant.call = _call_with_session

    # ── 3. Wrap the SDK search to inject session_id from the ctxvar ──
    try:
        import cognee.api.v1.search as _search_pkg
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] cognee.api.v1.search not importable ({exc}) — "
            "session_id injection skipped",
            file=sys.stderr,
        )
        return

    if not getattr(_search_pkg.search, "_session_id_injected", False):
        _orig_search = _search_pkg.search

        async def _search_with_session(*args: Any, **kwargs: Any) -> Any:
            if kwargs.get("session_id") is None:
                sid = _SEARCH_SESSION_ID_CTX.get()
                if sid:
                    kwargs["session_id"] = sid
            return await _orig_search(*args, **kwargs)

        _search_with_session._session_id_injected = True  # type: ignore[attr-defined]
        # Preserve the node_name patch marker so a re-run of that patch is a no-op.
        _search_with_session._node_name_patched = getattr(  # type: ignore[attr-defined]
            _orig_search, "_node_name_patched", False
        )
        _search_pkg.search = _search_with_session

    print(
        "[run_upstream_cognee] patched POST /api/v1/search to forward session_id "
        "into cognee.search (conversational memory; requires CACHING=true)"
    )


def _apply_milvus_dataset_database_handler_patch() -> None:
    """Register a Milvus dataset-database handler so access control works.

    cognee core ships dataset-database handlers only for ``lancedb`` /
    ``pgvector`` (vector). With ``VECTOR_DB_PROVIDER=milvus`` and
    ``ENABLE_BACKEND_ACCESS_CONTROL=true``, ``multi_user_support_possible()``
    raises because no ``milvus`` handler is registered. We register one
    (mapping each dataset to its own Milvus database) via cognee's
    ``use_dataset_database_handler`` hook, and point
    ``VECTOR_DATASET_DATABASE_HANDLER=milvus`` at it in the env.

    We also add ``milvus`` to ``VECTOR_DBS_WITH_MULTI_USER_SUPPORT``, which
    ``is_multi_user_support_possible()`` consults on the dataset-delete path
    (``delete_dataset_nodes_and_edges``); without it, deletes take the
    non-multi-user branch and fetch the wrong (global) nodes.

    No-op unless ``VECTOR_DB_PROVIDER`` is ``milvus``. Must run before the
    first ``backend_access_control_enabled()`` / ``create_vector_engine``
    call (startup lifespan migrations satisfy this). Idempotent.
    """
    if os.getenv("VECTOR_DB_PROVIDER", "").strip().lower() != "milvus":
        return

    try:
        from cognee.infrastructure.databases.dataset_database_handler import (
            use_dataset_database_handler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee "
            f"use_dataset_database_handler ({exc}); cannot register Milvus "
            "dataset-database handler. ENABLE_BACKEND_ACCESS_CONTROL=true will fail.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.milvus_dataset_database_handler import (
            MilvusDatasetDatabaseHandler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import MilvusDatasetDatabaseHandler "
            f"({exc}); cannot enable Milvus access control.",
            file=sys.stderr,
        )
        return

    use_dataset_database_handler("milvus", MilvusDatasetDatabaseHandler, "milvus")

    # Keep the list-based multi-user gate (used by the dataset-delete path)
    # consistent with the handler registration.
    try:
        import cognee.context_global_variables as _cgv

        if "milvus" not in _cgv.VECTOR_DBS_WITH_MULTI_USER_SUPPORT:
            _cgv.VECTOR_DBS_WITH_MULTI_USER_SUPPORT.append("milvus")
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] registered Milvus handler but could not add "
            f"'milvus' to VECTOR_DBS_WITH_MULTI_USER_SUPPORT ({exc}); dataset "
            "delete may use the wrong branch.",
            file=sys.stderr,
        )

    print(
        "[run_upstream_cognee] registered Milvus dataset-database handler "
        "(set VECTOR_DATASET_DATABASE_HANDLER=milvus to enable per-dataset "
        "databases under ENABLE_BACKEND_ACCESS_CONTROL=true)"
    )


def _apply_turbopuffer_vector_adapter_patch() -> None:
    """Register the vendored Turbopuffer adapter so ``VECTOR_DB_PROVIDER=turbopuffer`` works.

    cognee 1.1's ``create_vector_engine`` only knows LanceDB / PGVector /
    ChromaDB / Neptune natively; Turbopuffer is a *community adapter*. The
    published ``cognee-community-vector-adapter-turbopuffer`` package can't be
    installed here (it hard-pins ``cognee==1.0.9`` and caps Python at 3.13), so
    we ship the adapter in ``upstream_ext/turbopuffer_adapter.py`` and register
    it ourselves.

    No-op unless ``VECTOR_DB_PROVIDER`` is ``turbopuffer``. Idempotent.
    """
    if os.getenv("VECTOR_DB_PROVIDER", "").strip().lower() != "turbopuffer":
        return

    try:
        from cognee.infrastructure.databases.vector.use_vector_adapter import (
            use_vector_adapter,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee use_vector_adapter "
            f"({exc}); cannot register Turbopuffer adapter.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.turbopuffer_adapter import TurbopufferAdapter as _Adapter
    except ImportError as exc:
        print(
            "[run_upstream_cognee] VECTOR_DB_PROVIDER=turbopuffer but the "
            f"Turbopuffer adapter could not be imported ({exc}). Install "
            "turbopuffer in the cognee venv: pip install 'turbopuffer>=0.5.0'.",
            file=sys.stderr,
        )
        return

    use_vector_adapter("turbopuffer", _Adapter)
    print(
        "[run_upstream_cognee] registered Turbopuffer vector adapter "
        "(VECTOR_DB_PROVIDER=turbopuffer -> "
        "upstream_ext.turbopuffer_adapter.TurbopufferAdapter)"
    )


def _apply_turbopuffer_dataset_database_handler_patch() -> None:
    """Register a Turbopuffer dataset-database handler so access control works.

    No-op unless ``VECTOR_DB_PROVIDER`` is ``turbopuffer``. Idempotent.
    """
    if os.getenv("VECTOR_DB_PROVIDER", "").strip().lower() != "turbopuffer":
        return

    try:
        from cognee.infrastructure.databases.dataset_database_handler import (
            use_dataset_database_handler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee "
            f"use_dataset_database_handler ({exc}); cannot register Turbopuffer "
            "dataset-database handler.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.turbopuffer_dataset_database_handler import (
            TurbopufferDatasetDatabaseHandler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import TurbopufferDatasetDatabaseHandler "
            f"({exc}); cannot enable Turbopuffer access control.",
            file=sys.stderr,
        )
        return

    use_dataset_database_handler(
        "turbopuffer", TurbopufferDatasetDatabaseHandler, "turbopuffer"
    )

    try:
        import cognee.context_global_variables as _cgv

        if "turbopuffer" not in _cgv.VECTOR_DBS_WITH_MULTI_USER_SUPPORT:
            _cgv.VECTOR_DBS_WITH_MULTI_USER_SUPPORT.append("turbopuffer")
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] registered Turbopuffer handler but could not add "
            f"'turbopuffer' to VECTOR_DBS_WITH_MULTI_USER_SUPPORT ({exc}).",
            file=sys.stderr,
        )

    print(
        "[run_upstream_cognee] registered Turbopuffer dataset-database handler "
        "(set VECTOR_DATASET_DATABASE_HANDLER=turbopuffer under "
        "ENABLE_BACKEND_ACCESS_CONTROL=true)"
    )


def _apply_memgraph_graph_adapter_patch() -> None:
    """Register the vendored Memgraph adapter so ``GRAPH_DATABASE_PROVIDER=memgraph`` works.

    cognee 1.1's ``get_graph_engine`` only knows Ladybug/Kuzu / Neo4j /
    Postgres / Neptune natively; every other store is a *community adapter*
    registered into the graph ``supported_databases`` dict (which the factory
    checks BEFORE its built-in branches). The published
    ``cognee-community-graph-adapter-memgraph`` package can't be installed
    here (it hard-pins ``cognee[neo4j]==0.5.5`` and caps Python at 3.13), so
    we ship the adapter in ``upstream_ext/memgraph_adapter.py`` and register
    it ourselves.

    No-op unless ``GRAPH_DATABASE_PROVIDER`` is ``memgraph`` — so a
    Ladybug/Kuzu deployment pays nothing. Must run before the first
    ``get_graph_engine`` call (i.e. before any add/cognify/search), which
    startup easily satisfies. Idempotent: ``use_graph_adapter`` just
    overwrites the registry entry.
    """
    if os.getenv("GRAPH_DATABASE_PROVIDER", "").strip().lower() != "memgraph":
        return

    try:
        from cognee.infrastructure.databases.graph.use_graph_adapter import (
            use_graph_adapter,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee use_graph_adapter "
            f"({exc}); cannot register Memgraph adapter.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.memgraph_adapter import MemgraphAdapter
    except ImportError as exc:
        print(
            "[run_upstream_cognee] GRAPH_DATABASE_PROVIDER=memgraph but the "
            f"Memgraph adapter could not be imported ({exc}). Install the neo4j "
            "Bolt driver in the cognee venv: pip install neo4j. Cognee will fail "
            "to build a graph engine until this is fixed.",
            file=sys.stderr,
        )
        return

    use_graph_adapter("memgraph", MemgraphAdapter)
    print(
        "[run_upstream_cognee] registered Memgraph graph adapter "
        "(GRAPH_DATABASE_PROVIDER=memgraph -> "
        "upstream_ext.memgraph_adapter.MemgraphAdapter)"
    )


def _apply_memgraph_dataset_database_handler_patch() -> None:
    """Register a Memgraph dataset-database handler so access control works.

    cognee core ships graph dataset-database handlers only for ``ladybug`` /
    ``kuzu`` / ``postgres`` / ``neo4j_aura_dev``. With
    ``GRAPH_DATABASE_PROVIDER=memgraph`` and
    ``ENABLE_BACKEND_ACCESS_CONTROL=true``, ``multi_user_support_possible()``
    raises because no ``memgraph`` handler is registered (and the configured
    handler's provider would not match ``memgraph``). We register a
    PASS-THROUGH handler (every dataset maps to the single shared Memgraph
    instance — CE has no per-tenant databases) via cognee's
    ``use_dataset_database_handler`` hook, and point
    ``GRAPH_DATASET_DATABASE_HANDLER=memgraph`` at it in the env.

    We also add ``memgraph`` to ``GRAPH_DBS_WITH_MULTI_USER_SUPPORT``, which
    ``is_multi_user_support_possible()`` consults on the dataset-delete path;
    without it, deletes take the non-multi-user branch.

    No-op unless ``GRAPH_DATABASE_PROVIDER`` is ``memgraph``. Must run before
    the first ``backend_access_control_enabled()`` / ``get_graph_engine``
    call (startup lifespan migrations satisfy this). Idempotent.
    """
    if os.getenv("GRAPH_DATABASE_PROVIDER", "").strip().lower() != "memgraph":
        return

    try:
        from cognee.infrastructure.databases.dataset_database_handler import (
            use_dataset_database_handler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee "
            f"use_dataset_database_handler ({exc}); cannot register Memgraph "
            "dataset-database handler. ENABLE_BACKEND_ACCESS_CONTROL=true will fail.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.memgraph_dataset_database_handler import (
            MemgraphDatasetDatabaseHandler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import MemgraphDatasetDatabaseHandler "
            f"({exc}); cannot enable Memgraph access control.",
            file=sys.stderr,
        )
        return

    use_dataset_database_handler("memgraph", MemgraphDatasetDatabaseHandler, "memgraph")

    # Keep the list-based multi-user gate (used by the dataset-delete path)
    # consistent with the handler registration.
    try:
        import cognee.context_global_variables as _cgv

        if "memgraph" not in _cgv.GRAPH_DBS_WITH_MULTI_USER_SUPPORT:
            _cgv.GRAPH_DBS_WITH_MULTI_USER_SUPPORT.append("memgraph")
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] registered Memgraph handler but could not add "
            f"'memgraph' to GRAPH_DBS_WITH_MULTI_USER_SUPPORT ({exc}); dataset "
            "delete may use the wrong branch.",
            file=sys.stderr,
        )

    print(
        "[run_upstream_cognee] registered Memgraph dataset-database handler "
        "(set GRAPH_DATASET_DATABASE_HANDLER=memgraph to keep access control "
        "enabled under ENABLE_BACKEND_ACCESS_CONTROL=true; all datasets share "
        "one Memgraph graph)"
    )


def _apply_neptune_analytics_dataset_database_handler_patch() -> None:
    """Register a Neptune Analytics dataset-database handler so access control works.

    cognee core ships graph dataset-database handlers only for ``ladybug`` /
    ``kuzu`` / ``postgres`` / ``neo4j_aura_dev``. With
    ``GRAPH_DATABASE_PROVIDER=neptune_analytics`` and
    ``ENABLE_BACKEND_ACCESS_CONTROL=true``, ``multi_user_support_possible()``
    raises because no ``neptune_analytics`` handler is registered and the
    provider is not in ``GRAPH_DBS_WITH_MULTI_USER_SUPPORT``. We register a
    PASS-THROUGH handler (every dataset maps to the single shared Neptune
    Analytics graph — it is one managed AWS resource, addressed by graph id)
    via cognee's ``use_dataset_database_handler`` hook, and point
    ``GRAPH_DATASET_DATABASE_HANDLER=neptune_analytics`` at it in the env.

    We also add ``neptune_analytics`` to ``GRAPH_DBS_WITH_MULTI_USER_SUPPORT``,
    which ``is_multi_user_support_possible()`` consults on the dataset-delete
    path; without it, deletes take the non-multi-user branch.

    No-op unless ``GRAPH_DATABASE_PROVIDER`` is ``neptune_analytics``. Must run
    before the first ``backend_access_control_enabled()`` / ``get_graph_engine``
    call (startup lifespan migrations satisfy this). Idempotent.
    """
    if os.getenv("GRAPH_DATABASE_PROVIDER", "").strip().lower() != "neptune_analytics":
        return

    try:
        from cognee.infrastructure.databases.dataset_database_handler import (
            use_dataset_database_handler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee "
            f"use_dataset_database_handler ({exc}); cannot register Neptune "
            "Analytics dataset-database handler. ENABLE_BACKEND_ACCESS_CONTROL="
            "true will fail.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.neptune_analytics_dataset_database_handler import (
            NeptuneAnalyticsDatasetDatabaseHandler,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import "
            f"NeptuneAnalyticsDatasetDatabaseHandler ({exc}); cannot enable "
            "Neptune Analytics access control.",
            file=sys.stderr,
        )
        return

    use_dataset_database_handler(
        "neptune_analytics",
        NeptuneAnalyticsDatasetDatabaseHandler,
        "neptune_analytics",
    )

    # Keep the list-based multi-user gate (used by the dataset-delete path)
    # consistent with the handler registration.
    try:
        import cognee.context_global_variables as _cgv

        if "neptune_analytics" not in _cgv.GRAPH_DBS_WITH_MULTI_USER_SUPPORT:
            _cgv.GRAPH_DBS_WITH_MULTI_USER_SUPPORT.append("neptune_analytics")
    except Exception as exc:  # noqa: BLE001
        print(
            "[run_upstream_cognee] registered Neptune Analytics handler but could "
            f"not add 'neptune_analytics' to GRAPH_DBS_WITH_MULTI_USER_SUPPORT "
            f"({exc}); dataset delete may use the wrong branch.",
            file=sys.stderr,
        )

    print(
        "[run_upstream_cognee] registered Neptune Analytics dataset-database "
        "handler (set GRAPH_DATASET_DATABASE_HANDLER=neptune_analytics to keep "
        "access control enabled under ENABLE_BACKEND_ACCESS_CONTROL=true; all "
        "datasets share one Neptune Analytics graph)"
    )


def _apply_neptune_partition_graph_adapter_patch() -> None:
    """Register the partition-aware Neptune Analytics graph adapter.

    Neptune Analytics is one shared managed graph, so with
    ``ENABLE_BACKEND_ACCESS_CONTROL=true`` every dataset co-mingles and
    ``/api/v1/visualize`` (and EM graph stats) return EVERY dataset's data
    instead of just the requested collection's. We fix this the same way the
    Memgraph deployment does: register a subclass
    (``PartitionedNeptuneAnalyticsAdapter``) that stamps a ``__partition__``
    property on write and filters by it on read/delete.

    Wiring detail: cognee's ``get_graph_engine`` checks the graph
    ``supported_databases`` registry BEFORE its built-in ``neptune_analytics``
    branch. Registering our subclass under ``neptune_analytics`` therefore makes
    the factory take the *community-adapter* path, which passes
    ``database_name=<dataset graph_database_name>`` (the built-in branch does
    NOT) — that name is the per-dataset ``ds_<uuid>`` partition emitted by
    ``NeptuneAnalyticsDatasetDatabaseHandler``. Our subclass adapts the
    community-path kwargs (``graph_database_url`` -> graph id) back onto the
    native Neptune constructor.

    No-op unless ``GRAPH_DATABASE_PROVIDER=neptune_analytics`` AND
    ``GRAPH_DATASET_PARTITION`` is enabled. Must run before the first
    ``get_graph_engine`` call. Idempotent (``use_graph_adapter`` overwrites the
    registry entry).
    """
    if os.getenv("GRAPH_DATABASE_PROVIDER", "").strip().lower() != "neptune_analytics":
        return
    if os.getenv("GRAPH_DATASET_PARTITION", "").strip().lower() not in (
        "1",
        "true",
        "yes",
        "on",
    ):
        return

    try:
        from cognee.infrastructure.databases.graph.use_graph_adapter import (
            use_graph_adapter,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee use_graph_adapter "
            f"({exc}); cannot register partition-aware Neptune adapter. Graph "
            "datasets will co-mingle in the shared Neptune Analytics graph.",
            file=sys.stderr,
        )
        return

    try:
        from upstream_ext.neptune_partition_adapter import (
            PartitionedNeptuneAnalyticsAdapter,
        )
    except ImportError as exc:
        print(
            "[run_upstream_cognee] GRAPH_DATASET_PARTITION is on but the "
            f"partition-aware Neptune adapter could not be imported ({exc}); "
            "falling back to the shared (co-mingled) Neptune Analytics graph.",
            file=sys.stderr,
        )
        return

    use_graph_adapter("neptune_analytics", PartitionedNeptuneAnalyticsAdapter)
    print(
        "[run_upstream_cognee] registered partition-aware Neptune Analytics graph "
        "adapter (GRAPH_DATASET_PARTITION on -> per-dataset __partition__ "
        "isolation on the shared Neptune graph)"
    )


def _apply_video_loader_patch() -> None:
    """Register the vendored VideoLoader so videos are parsed into text.

    cognee ships audio/image loaders but no video loader. We vendor one at
    ``upstream_ext/video_loader.py`` (extract audio -> transcript + sample
    frames -> vision captions -> combined text) and register it at runtime via
    cognee's official ``use_loader`` hook — nothing inside the cognee package is
    modified.

    Steps:
      1. ``use_loader("video_loader", VideoLoader)`` adds it to the
         ``supported_loaders`` registry that ``create_loader_engine`` reads.
      2. ``LoaderEngine.get_loader`` auto-selects loaders whose names are in
         ``self.default_loader_priority`` (a hardcoded list), returning the FIRST
         whose ``can_handle()`` matches the content-sniffed mime. We wrap
         ``LoaderEngine.__init__`` to insert ``"video_loader"`` *immediately
         before* ``"docling_loader"``. Ordering matters:
         ``DoclingLoader.can_handle`` also claims ``video/*`` (routing it to
         docling's native-Whisper ASR pipeline, which is uninstallable on
         Python 3.14), so video_loader MUST precede docling_loader.
      3. Belt-and-suspenders: we ALSO wrap ``LoaderEngine.get_loader`` to force
         ``video_loader`` whenever the content-sniffed mime is ``video/*``. The
         upload is an extension-less temp file, so selection is purely
         content-based; forcing it here routes deterministically regardless of
         priority-list ordering or any other loader that might claim ``video/*``.

    Both must run BEFORE the first ``get_loader_engine()`` call (it is
    ``@lru_cache``d), which our startup patch phase satisfies. No conflict with
    the Docling ``get_loader`` wrapper: video extensions are not in
    ``COGNEE_DOCLING_EXTENSIONS`` (and the uploaded temp file is extension-less
    anyway), so that wrapper defers to the native selection — which now places
    ``video_loader`` ahead of ``docling_loader``.

    Disable with ``COGNEE_VIDEO_LOADER_ENABLED=false``. Idempotent.
    """
    if os.getenv("COGNEE_VIDEO_LOADER_ENABLED", "true").strip().lower() in {
        "0",
        "false",
        "no",
        "off",
    }:
        print(
            "[run_upstream_cognee] COGNEE_VIDEO_LOADER_ENABLED=false — "
            "video loader not registered."
        )
        return

    try:
        import cognee.infrastructure.loaders.LoaderEngine as _le_mod
        from cognee.infrastructure.loaders.get_loader_engine import get_loader_engine
        from cognee.infrastructure.loaders.use_loader import use_loader
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee loader engine — "
            f"is the cognee venv active? {exc}",
            file=sys.stderr,
        )
        raise

    try:
        from upstream_ext.video_loader import VideoLoader
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import upstream_ext.video_loader "
            f"({exc}); video loader NOT registered.",
            file=sys.stderr,
        )
        return

    # Warn (do not crash) if the media libraries aren't installed: registration
    # still succeeds, but load() will degrade (no frames / no audio).
    _missing = []
    try:
        import cv2  # noqa: F401
    except ImportError:
        _missing.append("opencv-python-headless")
    try:
        import imageio_ffmpeg  # noqa: F401
    except ImportError:
        _missing.append("imageio-ffmpeg")
    if _missing:
        print(
            "[run_upstream_cognee] WARNING: video loader registered but these "
            f"packages are missing in the cognee venv: {', '.join(_missing)}. "
            "Install them (see requirements-upstream.txt) for full video parsing.",
            file=sys.stderr,
        )

    use_loader("video_loader", VideoLoader)

    LoaderEngine = _le_mod.LoaderEngine
    if not getattr(LoaderEngine.__init__, "_video_priority_patched", False):
        _original_init = LoaderEngine.__init__

        def _patched_init(self: Any, *args: Any, **kwargs: Any) -> None:
            _original_init(self, *args, **kwargs)
            # Insert BEFORE docling_loader, not append. cognee's get_loader
            # walks default_loader_priority and returns the first loader whose
            # can_handle() matches the content-sniffed mime. DoclingLoader
            # claims video/* (it routes mp4 to its native-Whisper ASR pipeline,
            # which is uninstallable on Python 3.14 -> ImportError). Appending
            # video_loader at the end let Docling win first; placing it just
            # ahead of docling_loader makes video/* route here instead, while
            # still sitting after every specialized loader (text/pdf/image/
            # audio/csv/...), so nothing else is affected.
            if "video_loader" not in self.default_loader_priority:
                try:
                    _idx = self.default_loader_priority.index("docling_loader")
                except ValueError:
                    _idx = len(self.default_loader_priority)
                self.default_loader_priority.insert(_idx, "video_loader")

        _patched_init._video_priority_patched = True  # type: ignore[attr-defined]
        _patched_init.__wrapped__ = _original_init  # type: ignore[attr-defined]
        LoaderEngine.__init__ = _patched_init  # type: ignore[method-assign]

    # Belt-and-suspenders: also WRAP get_loader to force video_loader for any
    # file whose *content-sniffed* mime is video/* (or whose extension is a
    # known video type). The priority insert above is usually enough, but the
    # uploaded file arrives as an extension-less temp path, so selection depends
    # entirely on content sniffing — and DoclingLoader.can_handle also claims
    # video/*. Deterministically routing here (before the native priority walk,
    # exactly like the docling-document wrapper does for documents) guarantees
    # video/* never falls through to Docling's Python-3.14-broken ASR pipeline.
    # This wraps whatever get_loader is currently installed (the docling
    # wrapper, applied earlier in main()), so both compose cleanly.
    if not getattr(LoaderEngine.get_loader, "_video_getloader_patched", False):
        from pathlib import Path as _Path

        from cognee.infrastructure.files.utils.guess_file_type import (
            guess_file_type as _guess_file_type,
        )

        _prev_get_loader = LoaderEngine.get_loader

        def _patched_get_loader_video(
            self: Any,
            file_path: str,
            preferred_loaders: Any = None,
        ) -> Any:
            # Never override an explicit per-call preferred_loaders request.
            if not preferred_loaders:
                video = self._loaders.get("video_loader")
                if video is not None:
                    path_ext = _Path(file_path).suffix.lstrip(".").lower()
                    sniff_mime, sniff_ext = "", ""
                    try:
                        _info = _guess_file_type(file_path)
                        sniff_mime = getattr(_info, "mime", "") or ""
                        sniff_ext = getattr(_info, "extension", "") or ""
                    except Exception:  # noqa: BLE001 - sniffing must never crash selection
                        pass
                    if video.can_handle(
                        extension=path_ext, mime_type=sniff_mime
                    ) or video.can_handle(extension=sniff_ext, mime_type=sniff_mime):
                        return video
            return _prev_get_loader(self, file_path, preferred_loaders)

        _patched_get_loader_video._video_getloader_patched = True  # type: ignore[attr-defined]
        _patched_get_loader_video.__wrapped__ = _prev_get_loader  # type: ignore[attr-defined]
        LoaderEngine.get_loader = _patched_get_loader_video  # type: ignore[method-assign]

    # Drop any engine built before the loader/priority were registered.
    try:
        get_loader_engine.cache_clear()
    except AttributeError:
        pass

    print(
        "[run_upstream_cognee] registered video_loader "
        "(upstream_ext.video_loader.VideoLoader) for video/* uploads "
        "(audio transcript + frame captions -> text -> graph). "
        "Disable with COGNEE_VIDEO_LOADER_ENABLED=false."
    )


def _apply_audio_loader_patch() -> None:
    """Register the vendored AudioLoader override so standalone audio uploads
    are transcribed robustly (transcode -> WAV -> transcript -> text -> graph).

    cognee's built-in ``audio_loader`` passes the raw local upload straight to
    the transcription API, which breaks on a LiteLLM/Azure Whisper backend:
    Azure rejects files without a recognized extension (or codecs it doesn't
    support, e.g. aac/amr/aiff), and cognee's ``create_transcript`` retries a
    permanent 400 for ~128s. Our override (``upstream_ext/audio_loader.py``)
    transcodes any audio to a 16 kHz mono WAV and calls litellm directly.

    We insert ``"audio_loader_ext"`` *immediately before* ``"audio_loader"`` in
    ``default_loader_priority`` so it wins for audio files, and (belt-and-
    suspenders) wrap ``get_loader`` to force it for any ``audio/*`` content-
    sniffed mime. Composes cleanly with the docling/video wrappers applied
    earlier. Disable with ``COGNEE_AUDIO_LOADER_ENABLED=false``. Idempotent.
    """
    if os.getenv("COGNEE_AUDIO_LOADER_ENABLED", "true").strip().lower() in {
        "0",
        "false",
        "no",
        "off",
    }:
        print(
            "[run_upstream_cognee] COGNEE_AUDIO_LOADER_ENABLED=false — "
            "audio loader override not registered (using cognee's built-in)."
        )
        return

    try:
        import cognee.infrastructure.loaders.LoaderEngine as _le_mod
        from cognee.infrastructure.loaders.get_loader_engine import get_loader_engine
        from cognee.infrastructure.loaders.use_loader import use_loader
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import cognee loader engine — "
            f"is the cognee venv active? {exc}",
            file=sys.stderr,
        )
        raise

    try:
        from upstream_ext.audio_loader import AudioLoader
    except ImportError as exc:
        print(
            "[run_upstream_cognee] could not import upstream_ext.audio_loader "
            f"({exc}); audio loader override NOT registered.",
            file=sys.stderr,
        )
        return

    # Warn (do not crash) if ffmpeg isn't available: registration still
    # succeeds, but transcode degrades to sending the original file.
    try:
        import imageio_ffmpeg  # noqa: F401
    except ImportError:
        print(
            "[run_upstream_cognee] WARNING: audio loader override registered but "
            "imageio-ffmpeg is missing in the cognee venv; audio transcode to WAV "
            "is disabled (see requirements-upstream.txt).",
            file=sys.stderr,
        )

    use_loader("audio_loader_ext", AudioLoader)

    LoaderEngine = _le_mod.LoaderEngine
    if not getattr(LoaderEngine.__init__, "_audio_priority_patched", False):
        _original_init = LoaderEngine.__init__

        def _patched_init(self: Any, *args: Any, **kwargs: Any) -> None:
            _original_init(self, *args, **kwargs)
            # Insert BEFORE the built-in audio_loader so our override wins for
            # audio files, while sitting after the text/pdf/image loaders.
            if "audio_loader_ext" not in self.default_loader_priority:
                try:
                    _idx = self.default_loader_priority.index("audio_loader")
                except ValueError:
                    _idx = len(self.default_loader_priority)
                self.default_loader_priority.insert(_idx, "audio_loader_ext")

        _patched_init._audio_priority_patched = True  # type: ignore[attr-defined]
        # Preserve any prior wrapper marker (video) so both stay idempotent.
        if getattr(_original_init, "_video_priority_patched", False):
            _patched_init._video_priority_patched = True  # type: ignore[attr-defined]
        _patched_init.__wrapped__ = _original_init  # type: ignore[attr-defined]
        LoaderEngine.__init__ = _patched_init  # type: ignore[method-assign]

    # Belt-and-suspenders: force audio_loader_ext for any file whose
    # content-sniffed mime is audio/* (extension-less temp uploads). Wraps
    # whatever get_loader is currently installed (docling + video wrappers).
    if not getattr(LoaderEngine.get_loader, "_audio_getloader_patched", False):
        from pathlib import Path as _Path

        from cognee.infrastructure.files.utils.guess_file_type import (
            guess_file_type as _guess_file_type,
        )

        _prev_get_loader = LoaderEngine.get_loader

        def _patched_get_loader_audio(
            self: Any,
            file_path: str,
            preferred_loaders: Any = None,
        ) -> Any:
            if not preferred_loaders:
                audio = self._loaders.get("audio_loader_ext")
                if audio is not None:
                    path_ext = _Path(file_path).suffix.lstrip(".").lower()
                    sniff_mime, sniff_ext = "", ""
                    try:
                        _info = _guess_file_type(file_path)
                        sniff_mime = getattr(_info, "mime", "") or ""
                        sniff_ext = getattr(_info, "extension", "") or ""
                    except Exception:  # noqa: BLE001 - sniffing must never crash selection
                        pass
                    if audio.can_handle(
                        extension=path_ext, mime_type=sniff_mime
                    ) or audio.can_handle(extension=sniff_ext, mime_type=sniff_mime):
                        return audio
            return _prev_get_loader(self, file_path, preferred_loaders)

        _patched_get_loader_audio._audio_getloader_patched = True  # type: ignore[attr-defined]
        if getattr(_prev_get_loader, "_video_getloader_patched", False):
            _patched_get_loader_audio._video_getloader_patched = True  # type: ignore[attr-defined]
        _patched_get_loader_audio.__wrapped__ = _prev_get_loader  # type: ignore[attr-defined]
        LoaderEngine.get_loader = _patched_get_loader_audio  # type: ignore[method-assign]

    # Drop any engine built before the loader/priority were registered.
    try:
        get_loader_engine.cache_clear()
    except AttributeError:
        pass

    print(
        "[run_upstream_cognee] registered audio_loader_ext "
        "(upstream_ext.audio_loader.AudioLoader) for audio/* uploads "
        "(transcode -> WAV -> transcript -> text -> graph). "
        "Disable with COGNEE_AUDIO_LOADER_ENABLED=false."
    )


def main() -> None:
    # Order matters: .env first → os.environ correct → storage paths
    # resolve to the configured locations, not the defaults. Alembic
    # patch must be applied before `cognee.api.client` runs migrations.
    # FastAPI lifespan wrapper must be applied before FastAPI() runs
    # (i.e. before cognee.api.client imports).
    _force_unbuffered_stdout()
    _load_upstream_env()
    _ensure_storage_directories()
    _preload_libmagic()
    _apply_lifespan_tracing_patch()
    _apply_alembic_acl_migration_patch()
    _apply_sqlite_concurrency_patch()
    _apply_litellm_dimensions_patch()
    # Must run AFTER the dimensions-strip patch so it chains on top of it.
    _apply_cohere_embedding_truncation_patch()
    # Cap simultaneous embedding HTTP calls to the shared LiteLLM proxy
    # (EMBEDDING_MAX_CONCURRENCY, default 3) AND raise cognee's hardcoded 30s
    # per-attempt timeout (EMBEDDING_REQUEST_TIMEOUT, default 180s). Together
    # these stop the "Status code: 422" timeout floods during cognify: a
    # bounded queue drains in waves that finish well inside the larger
    # timeout. Both must run AFTER the dimensions/cohere patches above.
    _apply_embedding_concurrency_limit_patch()
    _apply_embedding_request_timeout_patch()
    # Route document formats (COGNEE_DOCLING_EXTENSIONS) through Docling;
    # all other file types keep cognee's native loader selection.
    _apply_docling_document_loader_patch()
    # Register the vendored video loader (video/* -> audio transcript + frame
    # captions -> text -> graph). No-op when COGNEE_VIDEO_LOADER_ENABLED=false.
    # Must run before the first get_loader_engine() (lru_cache); the wrapper
    # inserts video_loader ahead of docling_loader so plain .mp4 uploads route to
    # it. Independent of the Docling wrapper above (video exts aren't in
    # COGNEE_DOCLING_EXTENSIONS).
    _apply_video_loader_patch()
    # Register the vendored audio loader override (audio/* -> transcode to WAV ->
    # transcript -> text -> graph). No-op when COGNEE_AUDIO_LOADER_ENABLED=false.
    # Wins over cognee's built-in audio_loader, which sends raw local uploads to
    # Whisper and 400s on unrecognized formats / retries a permanent error 128s.
    _apply_audio_loader_patch()
    # Windows-only fix for s3:// ingest: close the pulled temp file before the
    # loader re-opens it (NamedTemporaryFile holds an exclusive lock on Windows).
    # No-op in effect when STORAGE_BACKEND is local. Must run before any /add.
    _apply_s3_temp_file_windows_patch()
    # OCR is left ENABLED (Docling's default) so scanned / image-only PDFs are
    # still read. The previous FileNotFoundError came from RapidOCR falling
    # back to its broken `torch` engine because `onnxruntime` was missing;
    # installing `onnxruntime` (see requirements-upstream.txt) makes RapidOCR
    # use its default ONNX engine, which downloads its models on demand.

    # Register the vendored Milvus community adapter when VECTOR_DB_PROVIDER=
    # milvus (no-op otherwise). Must precede the first create_vector_engine
    # call so the provider resolves to our adapter.
    _apply_milvus_vector_adapter_patch()
    # Register the Milvus dataset-database handler so per-dataset isolation
    # works under ENABLE_BACKEND_ACCESS_CONTROL=true (no-op otherwise). Must
    # run before the first backend_access_control_enabled() check.
    _apply_milvus_dataset_database_handler_patch()

    # Register the vendored Turbopuffer adapter when VECTOR_DB_PROVIDER=
    # turbopuffer (no-op otherwise).
    _apply_turbopuffer_vector_adapter_patch()
    _apply_turbopuffer_dataset_database_handler_patch()

    # Register the vendored Memgraph graph adapter when GRAPH_DATABASE_PROVIDER=
    # memgraph (no-op otherwise). Must precede the first get_graph_engine call
    # so the provider resolves to our adapter.
    _apply_memgraph_graph_adapter_patch()
    # Register the Memgraph dataset-database handler so access control stays
    # enabled with the (shared) Memgraph graph under
    # ENABLE_BACKEND_ACCESS_CONTROL=true (no-op otherwise). Must run before the
    # first backend_access_control_enabled() check.
    _apply_memgraph_dataset_database_handler_patch()
    # Same, for Neptune Analytics: cognee uses its native neptune_analytics graph
    # adapter (no graph-adapter registration needed), but ships no dataset handler
    # for it — register a pass-through one so access control stays enabled with the
    # (shared) Neptune Analytics graph (no-op unless provider=neptune_analytics).
    _apply_neptune_analytics_dataset_database_handler_patch()
    # Register the partition-aware Neptune Analytics graph adapter when
    # GRAPH_DATABASE_PROVIDER=neptune_analytics AND GRAPH_DATASET_PARTITION is
    # on, so datasets are isolated (__partition__ stamp/filter) on the shared
    # Neptune graph instead of co-mingling. No-op otherwise. Must precede the
    # first get_graph_engine call so the provider resolves to our subclass.
    _apply_neptune_partition_graph_adapter_patch()

    # Thread node_name (app_id/NodeSet) into the RAG_COMPLETION & CHUNKS
    # retrievers so app-scoped search stops leaking other apps' chunks.
    # Provider-agnostic (no-op without an app filter); safe before serving.
    _apply_retriever_node_name_patch()

    # Uvicorn 0.47.0 on Python 3.14.3 has a confirmed-broken ASGI
    # lifespan handler — the lifespan reaches ``yield`` (verified by
    # tracing) but uvicorn never fires its
    # ``Application startup complete`` callback, so the port is never
    # bound. The bypass below runs the lifespan in our own event loop
    # and tells uvicorn ``lifespan="off"`` to skip its broken code path.
    # Add session_id to SearchPayloadDTO BEFORE the app is built (the next
    # import constructs the FastAPI app + search route). FastAPI snapshots the
    # request-body validator and OpenAPI schema at route-build time, so the DTO
    # field MUST exist now or the live route would keep dropping session_id and
    # every conversational search would collapse to cognee's 'default_session'.
    _ensure_search_session_id_dto()
    import cognee.api.client as _cognee_api  # type: ignore[import-not-found]
    _apply_uvicorn_lifespan_bypass_patch()

    # Mount EM's structural code-graph wrapper endpoints onto the cognee
    # app. ``app`` is fully built here and the lifespan has NOT run yet
    # (it runs inside the patched start_api_server), so include_router is
    # safe. This is the single place the structural code path touches the
    # cognee SDK; siblings reach it over plain HTTP.
    _mount_code_wrapper_endpoints(_cognee_api.app)

    # Make the stock POST /api/v1/search accept a session_id and forward it
    # into cognee.search so HTTP callers (EM -> IH) get Cognee's session /
    # short-term conversational memory. Runs AFTER the app + node_name patch so
    # it wraps the route handler and chains on top of the node_name search wrap.
    # No-op (logged) on any cognee shape mismatch; requires CACHING=true.
    _apply_search_session_id_patch(_cognee_api.app)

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
