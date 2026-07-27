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

import asyncio
import contextvars
import importlib
import os
import random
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
    # Opt-out: keep the `dimensions` kwarg so the proxy honours a reduced
    # width (e.g. Azure text-embedding-3-large @ 1024 for apples-to-apples
    # vs Titan @ 1024). Default stays "strip" because some proxy/Azure
    # deployments 400 on the dimensions/embedding_types params. Titan v2
    # already defaults to 1024, so it does NOT need this flag.
    _keep_dimensions = os.getenv(
        "COGNEE_EMBED_KEEP_DIMENSIONS", ""
    ).strip().lower() in ("1", "true", "yes", "on")

    async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
        if not _keep_dimensions and "dimensions" in kwargs:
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
    if _keep_dimensions:
        print(
            "[run_upstream_cognee] dimensions-strip patch installed in "
            "KEEP mode (COGNEE_EMBED_KEEP_DIMENSIONS=true) — `dimensions` "
            "is forwarded to the proxy (e.g. Azure @1024)"
        )
    else:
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


def _apply_stage_timing_patch() -> None:
    """Log per-stage wall-clock timing for the cognify pipeline.

    Purely observational: it wraps the coroutine stage functions captured by
    each ``Task`` so we can see where a cognify run actually spends its time —
    LLM graph extraction vs. embedding + graph write vs. chunk/classify — without
    changing any behavior or results.

    Emits one line per stage invocation (logger ``cognee.stage_timing``)::

        [stage-timing] stage=extract_graph_and_summarize call=182.4s
            cumulative=182.4s max=182.4s calls=1 embed_cumulative=21.3s

    ``cumulative``/``max`` sum across the concurrently-processed documents, so
    ``max`` approximates the critical-path contribution of that stage. Embedding
    time is accumulated separately (by wrapping ``LiteLLMEmbeddingEngine.embed_text``)
    so the ``add_data_points`` bucket can be split:
    ``graph_write+store  ≈  add_data_points_cumulative − embed_cumulative``.

    Disable with ``COGNEE_STAGE_TIMING=false``.
    """
    import time
    import inspect
    import logging
    import threading as _threading

    if os.environ.get("COGNEE_STAGE_TIMING", "true").strip().lower() in ("0", "false", "no", "off"):
        print("[run_upstream_cognee] stage-timing disabled via COGNEE_STAGE_TIMING")
        return

    try:
        from cognee.modules.pipelines.tasks.task import Task
    except ImportError:
        print(
            "[run_upstream_cognee] Task not importable — stage-timing patch skipped",
            file=sys.stderr,
        )
        return

    if getattr(Task, "_stage_timing_patched", False):
        return

    logger = logging.getLogger("cognee.stage_timing")

    # Cognify pipeline stages worth timing (all plain async coroutines in 1.1.x).
    _TIMED_STAGES = {
        "classify_documents",
        "extract_chunks_from_documents",
        "extract_graph_and_summarize",          # LLM entity/relationship extraction
        "add_data_points",                      # embed (Milvus) + graph write (Neptune)
        "extract_events_and_timestamps",        # temporal pipeline
        "extract_knowledge_graph_from_events",  # temporal pipeline
    }

    _lock = _threading.Lock()
    _totals: dict[str, dict[str, float]] = {}

    def _record(name: str, dt: float) -> dict[str, float]:
        with _lock:
            slot = _totals.setdefault(name, {"total": 0.0, "calls": 0.0, "max": 0.0})
            slot["total"] += dt
            slot["calls"] += 1.0
            if dt > slot["max"]:
                slot["max"] = dt
            return dict(slot)

    _original_init = Task.__init__

    def _timing_init(self, *args, **kwargs):
        _original_init(self, *args, **kwargs)
        exe = getattr(self, "executable", None)
        name = getattr(exe, "__name__", None)
        if (
            name in _TIMED_STAGES
            and asyncio.iscoroutinefunction(exe)
            and not getattr(exe, "_stage_timed", False)
        ):
            async def _timed(*a, __orig=exe, __name=name, **kw):
                t0 = time.perf_counter()
                try:
                    return await __orig(*a, **kw)
                finally:
                    dt = time.perf_counter() - t0
                    slot = _record(__name, dt)
                    embed_cumulative = _totals.get("_embed", {}).get("total", 0.0)
                    logger.info(
                        "[stage-timing] stage=%s call=%.2fs cumulative=%.2fs "
                        "max=%.2fs calls=%d embed_cumulative=%.2fs",
                        __name, dt, slot["total"], slot["max"],
                        int(slot["calls"]), embed_cumulative,
                    )

            _timed._stage_timed = True  # type: ignore[attr-defined]
            _timed.__name__ = name
            _timed.__wrapped__ = exe  # type: ignore[attr-defined]
            self.executable = _timed
            # executable is still a coroutine function → keep the coroutine path
            self._execute_method = self.execute_coroutine
        elif (
            name in _TIMED_STAGES
            and inspect.isasyncgenfunction(exe)
            and not getattr(exe, "_stage_timed", False)
        ):
            # Async-generator stages (e.g. extract_chunks_from_documents =
            # document parse + chunk). Sum ONLY the time spent *producing* each
            # item inside the generator (the span of each __anext__), so the
            # downstream consumer's time between yields is excluded — this gives
            # a clean parse+chunk wall-clock instead of end-to-end drain time.
            async def _timed_gen(*a, __orig=exe, __name=name, **kw):
                agen = __orig(*a, **kw)
                gen_time = 0.0
                try:
                    while True:
                        t0 = time.perf_counter()
                        try:
                            item = await agen.__anext__()
                        except StopAsyncIteration:
                            break
                        gen_time += time.perf_counter() - t0
                        yield item
                finally:
                    slot = _record(__name, gen_time)
                    embed_cumulative = _totals.get("_embed", {}).get("total", 0.0)
                    logger.info(
                        "[stage-timing] stage=%s call=%.2fs cumulative=%.2fs "
                        "max=%.2fs calls=%d embed_cumulative=%.2fs "
                        "(in-generator parse+chunk time)",
                        __name, gen_time, slot["total"], slot["max"],
                        int(slot["calls"]), embed_cumulative,
                    )

            _timed_gen._stage_timed = True  # type: ignore[attr-defined]
            _timed_gen.__name__ = name
            _timed_gen.__wrapped__ = exe  # type: ignore[attr-defined]
            self.executable = _timed_gen
            # executable is still an async-generator function → keep that path
            self._execute_method = self.execute_async_generator

    Task.__init__ = _timing_init
    Task._stage_timing_patched = True  # type: ignore[attr-defined]

    # Accumulate embedding time so add_data_points can be split into
    # embed vs. graph-write. Wrap the (already fully-patched) embed_text.
    try:
        from cognee.infrastructure.databases.vector.embeddings.LiteLLMEmbeddingEngine import (
            LiteLLMEmbeddingEngine,
        )

        if not getattr(LiteLLMEmbeddingEngine, "_stage_timing_embed_patched", False):
            _orig_embed = LiteLLMEmbeddingEngine.embed_text

            async def _timed_embed(self, *a, __orig=_orig_embed, **kw):
                t0 = time.perf_counter()
                try:
                    return await __orig(self, *a, **kw)
                finally:
                    _record("_embed", time.perf_counter() - t0)

            _timed_embed.__wrapped__ = _orig_embed  # type: ignore[attr-defined]
            LiteLLMEmbeddingEngine.embed_text = _timed_embed  # type: ignore[method-assign]
            LiteLLMEmbeddingEngine._stage_timing_embed_patched = True  # type: ignore[attr-defined]
    except Exception as exc:  # observability only — never fail startup
        print(
            f"[run_upstream_cognee] stage-timing embed hook skipped: {exc}",
            file=sys.stderr,
        )

    print(
        "[run_upstream_cognee] patched stage-timing: per-stage cognify wall-clock "
        "logging enabled (logger 'cognee.stage_timing'; disable via COGNEE_STAGE_TIMING=false)"
    )


def _apply_summary_fast_model_patch() -> None:
    """Route cognify *summarization* through the fast LLM model.

    ``extract_graph_and_summarize`` runs two LLM workloads per chunk concurrently:
    graph extraction (entities + relationships) and text summarization. Both go
    through ``LLMGateway.acreate_structured_output`` → ``get_llm_client()``, which
    always uses the main ``LLM_MODEL`` (e.g. Sonnet). Relationship extraction needs
    that accuracy; per-chunk summaries are far more tolerant of a smaller model.

    This patch points ONLY the summarization call (``summarize_text`` →
    ``extract_summary``) at ``FAST_LLM_MODEL`` (e.g. Haiku), leaving graph
    extraction on the main model. It builds a dedicated fast client via the
    existing client factory/cache (no global-config mutation — extraction and
    summarization run concurrently in the same event loop, so mutating the shared
    LLMConfig would corrupt the parallel extraction call).

    Controls:
      * ``FAST_LLM_MODEL``            — model to use (required; no-op if unset).
      * ``COGNEE_SUMMARY_USE_FAST_MODEL`` — set false/0/no to disable (default on).

    Safe: any failure falls back to the original summarization path.
    """
    import logging

    if os.environ.get("COGNEE_SUMMARY_USE_FAST_MODEL", "true").strip().lower() in (
        "0", "false", "no", "off",
    ):
        print("[run_upstream_cognee] summary-fast-model disabled via COGNEE_SUMMARY_USE_FAST_MODEL")
        return

    fast_model = os.environ.get("FAST_LLM_MODEL", "").strip()
    if not fast_model:
        print(
            "[run_upstream_cognee] FAST_LLM_MODEL not set — summarization stays on "
            "LLM_MODEL (summary-fast-model patch skipped)"
        )
        return

    try:
        # NB: use import_module, NOT ``import a.b.summarize_text as m``.
        # cognee/tasks/summarization/__init__.py re-exports the *function*
        # ``summarize_text`` (``from .summarize_text import summarize_text``),
        # which shadows the submodule attribute of the same name. The ``import
        # ... as`` form then binds to the function, giving
        # "'function' object has no attribute 'extract_summary'".
        # import_module returns the real module object from sys.modules.
        _summarize_mod = importlib.import_module("cognee.tasks.summarization.summarize_text")
        from cognee.infrastructure.llm import get_llm_config
        from cognee.infrastructure.llm.prompts import read_query_prompt
        from cognee.infrastructure.llm.structured_output_framework.litellm_instructor.llm.get_llm_client import (
            _build_llm_client_cache_key,
            _get_llm_client_cached,
        )
        from cognee.infrastructure.llm.utils import get_model_max_completion_tokens
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] summary-fast-model patch skipped (import): {exc}",
            file=sys.stderr,
        )
        return

    if getattr(_summarize_mod, "_summary_fast_model_patched", False):
        return

    if not hasattr(_summarize_mod, "extract_summary"):
        print(
            "[run_upstream_cognee] summary-fast-model patch skipped: "
            "summarize_text module has no 'extract_summary' symbol",
            file=sys.stderr,
        )
        return

    logger = logging.getLogger("cognee.stage_timing")
    _original_extract_summary = _summarize_mod.extract_summary

    def _build_fast_client():
        """Build (and cache) an LLM adapter bound to FAST_LLM_MODEL.

        Reuses the same provider / endpoint / api key / llm_args as the main
        client — only the model string changes. Uses the factory's own cache so
        we don't rebuild an adapter on every chunk.
        """
        cfg = get_llm_config()
        mmct = get_model_max_completion_tokens(fast_model)
        user_max = cfg.llm_max_completion_tokens
        max_tokens = min(mmct, user_max) if mmct is not None else user_max
        # Copy (not mutate) the shared config with only the model overridden.
        fast_cfg = cfg.model_copy(update={"llm_model": fast_model})
        cache_key = _build_llm_client_cache_key(fast_cfg, max_tokens)
        return _get_llm_client_cached(cache_key)

    async def _patched_extract_summary(content, response_model):
        try:
            client = _build_fast_client()
            system_prompt = read_query_prompt("summarize_content.txt") or ""
            return await client.acreate_structured_output(content, system_prompt, response_model)
        except Exception as exc:  # never break the pipeline over a summary
            logger.warning(
                "[summary-fast-model] fast summarization failed (%s); "
                "falling back to main LLM_MODEL",
                exc,
            )
            return await _original_extract_summary(content, response_model)

    _patched_extract_summary.__wrapped__ = _original_extract_summary  # type: ignore[attr-defined]
    _summarize_mod.extract_summary = _patched_extract_summary
    _summarize_mod._summary_fast_model_patched = True  # type: ignore[attr-defined]

    print(
        f"[run_upstream_cognee] patched summarization LLM: summaries now use "
        f"FAST_LLM_MODEL='{fast_model}' (graph extraction stays on LLM_MODEL; "
        f"disable via COGNEE_SUMMARY_USE_FAST_MODEL=false)"
    )


def _apply_substage_timing_patch() -> None:
    """Decompose ``extract_graph_and_summarize`` into its internal sub-steps.

    ``_apply_stage_timing_patch`` times the whole stage as one opaque bucket.
    This patch breaks that bucket into the concrete work cognee does per chunk,
    so we can see exactly where the LLM stage burns its time::

        extract_graph_and_summarize            (asyncio.gather of two branches)
          ├─ graph_branch          = extract_graph_from_data
          │    ├─ relationship_extraction = extract_content_graph      (LLM/chunk)
          │    ├─ existing_edge_lookup    = retrieve_existing_edges     (graph reads)
          │    ├─ graph_expansion         = expand_with_nodes_and_edges (entity build)
          │    └─ graph_integrate         = integrate_chunk_graphs
          └─ summary_branch        = summarize_text                     (LLM/chunk)

    Combined with the stage-timing line for ``extract_chunks_from_documents``
    (parse + chunk) this gives an end-to-end per-step breakdown.

    Purely observational. It wraps module-*global* names at their call-site
    module, so cognee's bare-name calls (``extract_content_graph(...)`` etc.)
    pick up the timed wrapper without touching behavior or results.

    Emits (logger ``cognee.stage_timing``)::

        [substage-timing] step=relationship_extraction call=6.12s
            cumulative=41.0s max=9.30s calls=7

    ``cumulative`` sums across chunks (gathered concurrently); ``max`` is the
    slowest single chunk (≈ that step's critical-path contribution); ``calls``
    is how many chunks/invocations were seen.

    Disable with ``COGNEE_STAGE_TIMING=false`` (shared master switch) or
    ``COGNEE_SUBSTAGE_TIMING=false`` (this patch only).
    """
    import time
    import inspect
    import logging
    import threading as _threading

    if os.environ.get("COGNEE_STAGE_TIMING", "true").strip().lower() in ("0", "false", "no", "off"):
        print("[run_upstream_cognee] substage-timing disabled via COGNEE_STAGE_TIMING")
        return
    if os.environ.get("COGNEE_SUBSTAGE_TIMING", "true").strip().lower() in ("0", "false", "no", "off"):
        print("[run_upstream_cognee] substage-timing disabled via COGNEE_SUBSTAGE_TIMING")
        return

    try:
        # import_module (NOT ``import a.b.x``): the cognee.tasks.graph package
        # __init__ re-exports the *functions* ``extract_graph_from_data`` /
        # ``extract_graph_and_summarize``, shadowing the submodules of the same
        # name. import_module returns the real submodule objects from sys.modules.
        egs_mod = importlib.import_module("cognee.tasks.graph.extract_graph_and_summarize")
        egfd_mod = importlib.import_module("cognee.tasks.graph.extract_graph_from_data")
    except ImportError as exc:
        print(
            f"[run_upstream_cognee] substage-timing patch skipped (import): {exc}",
            file=sys.stderr,
        )
        return

    logger = logging.getLogger("cognee.stage_timing")
    _lock = _threading.Lock()
    _totals: dict[str, dict[str, float]] = {}

    def _record(name: str, dt: float) -> dict[str, float]:
        with _lock:
            slot = _totals.setdefault(name, {"total": 0.0, "calls": 0.0, "max": 0.0})
            slot["total"] += dt
            slot["calls"] += 1.0
            if dt > slot["max"]:
                slot["max"] = dt
            return dict(slot)

    def _log(step: str, dt: float, slot: dict[str, float]) -> None:
        logger.info(
            "[substage-timing] step=%s call=%.2fs cumulative=%.2fs max=%.2fs calls=%d",
            step, dt, slot["total"], slot["max"], int(slot["calls"]),
        )

    def _wrap(module, attr: str, step: str) -> bool:
        """Wrap a module-global callable (coroutine or sync) with timing.

        Returns True if wrapped (or already wrapped), False if not found.
        """
        fn = getattr(module, attr, None)
        if fn is None:
            print(
                f"[run_upstream_cognee] substage-timing: {module.__name__}.{attr} "
                f"not found — step '{step}' skipped",
                file=sys.stderr,
            )
            return False
        if getattr(fn, "_substage_timed", False):
            return True

        if inspect.iscoroutinefunction(fn):
            async def _wrapper(*a, __orig=fn, __step=step, **kw):
                t0 = time.perf_counter()
                try:
                    return await __orig(*a, **kw)
                finally:
                    dt = time.perf_counter() - t0
                    _log(__step, dt, _record(__step, dt))
        else:
            def _wrapper(*a, __orig=fn, __step=step, **kw):  # type: ignore[misc]
                t0 = time.perf_counter()
                try:
                    return __orig(*a, **kw)
                finally:
                    dt = time.perf_counter() - t0
                    _log(__step, dt, _record(__step, dt))

        _wrapper._substage_timed = True  # type: ignore[attr-defined]
        _wrapper.__name__ = getattr(fn, "__name__", attr)
        _wrapper.__wrapped__ = fn  # type: ignore[attr-defined]
        setattr(module, attr, _wrapper)
        return True

    # Two top-level branches of extract_graph_and_summarize (run via asyncio.gather).
    _wrap(egs_mod, "extract_graph_from_data", "graph_branch")
    _wrap(egs_mod, "summarize_text", "summary_branch")

    # Internals of the graph branch — all module globals in extract_graph_from_data,
    # called by bare name (so patching the module attribute takes effect):
    #   extract_content_graph        -> per-chunk LLM entity/relationship extraction
    #   retrieve_existing_edges      -> graph read of already-known edges
    #   expand_with_nodes_and_edges  -> build DataPoints + resolve entities (sync)
    #   integrate_chunk_graphs       -> orchestrates the two above + persistence prep
    _wrap(egfd_mod, "extract_content_graph", "relationship_extraction")
    _wrap(egfd_mod, "retrieve_existing_edges", "existing_edge_lookup")
    _wrap(egfd_mod, "expand_with_nodes_and_edges", "graph_expansion")
    _wrap(egfd_mod, "integrate_chunk_graphs", "graph_integrate")

    print(
        "[run_upstream_cognee] patched substage-timing: extract_graph_and_summarize "
        "internals broken down (graph_branch/summary_branch, relationship_extraction, "
        "existing_edge_lookup, graph_expansion, graph_integrate) — logger "
        "'cognee.stage_timing'; disable via COGNEE_SUBSTAGE_TIMING=false"
    )


def _apply_backend_timing_patch() -> None:
    """Per-backend timing for graph (Neptune), vector (Milvus) and Postgres pool.

    Complements ``_apply_stage_timing_patch`` (which only sees pipeline *stages*)
    by breaking the opaque ``add_data_points`` bucket into its backend calls and
    surfacing DB connection pressure. All observational — never changes behavior.

    Emits (logger ``cognee.stage_timing``)::

        [backend-timing] op=neptune.add_edges call=0.412s cumulative=38.6s calls=94
        [backend-timing] op=milvus.create_data_points call=1.230s cumulative=22.1s calls=6
        [pg-pool] checked_out=34 capacity=200 ratio=0.17 (new high-water)

    * Neptune: wraps ``PartitionedNeptuneAnalyticsAdapter.query/add_nodes/add_edges``
      → isolates graph-write time (incl. connection-pool waits / conflict retries).
    * Milvus: wraps ``MilvusAdapter.create_collection/create_data_points/index_data_points``
      → isolates vector-write time (incl. gRPC connect).
    * Postgres: logs SQLAlchemy pool utilization on checkout at each new
      high-water mark ≥ ``COGNEE_PG_POOL_WARN_RATIO`` (default 0.80) — an early
      warning for the ``QueuePool limit ... timeout`` exhaustion.

    Disable with ``COGNEE_STAGE_TIMING=false`` (shared master switch).
    """
    import time
    import logging
    import threading as _threading

    if os.environ.get("COGNEE_STAGE_TIMING", "true").strip().lower() in ("0", "false", "no", "off"):
        print("[run_upstream_cognee] backend-timing disabled via COGNEE_STAGE_TIMING")
        return

    logger = logging.getLogger("cognee.stage_timing")
    _lock = _threading.Lock()
    _totals: dict[str, dict[str, float]] = {}

    def _record(name: str, dt: float) -> dict[str, float]:
        with _lock:
            slot = _totals.setdefault(name, {"total": 0.0, "calls": 0.0})
            slot["total"] += dt
            slot["calls"] += 1.0
            return dict(slot)

    def _wrap_async_method(cls: Any, method_name: str, label: str) -> bool:
        """Wrap an async method on a class with cumulative timing. Idempotent."""
        orig = getattr(cls, method_name, None)
        if orig is None or not asyncio.iscoroutinefunction(orig):
            return False
        if getattr(orig, "_backend_timed", False):
            return True

        async def _timed(self, *a, __orig=orig, __label=label, **kw):
            t0 = time.perf_counter()
            try:
                return await __orig(self, *a, **kw)
            finally:
                dt = time.perf_counter() - t0
                slot = _record(__label, dt)
                logger.info(
                    "[backend-timing] op=%s call=%.3fs cumulative=%.2fs calls=%d",
                    __label, dt, slot["total"], int(slot["calls"]),
                )

        _timed._backend_timed = True  # type: ignore[attr-defined]
        _timed.__name__ = getattr(orig, "__name__", method_name)
        _timed.__wrapped__ = orig  # type: ignore[attr-defined]
        setattr(cls, method_name, _timed)
        return True

    # --- Neptune (graph writes) --------------------------------------------
    try:
        from upstream_ext.neptune_partition_adapter import (
            PartitionedNeptuneAnalyticsAdapter,
        )
        wrapped = [
            _wrap_async_method(PartitionedNeptuneAnalyticsAdapter, "query", "neptune.query"),
            _wrap_async_method(PartitionedNeptuneAnalyticsAdapter, "add_nodes", "neptune.add_nodes"),
            _wrap_async_method(PartitionedNeptuneAnalyticsAdapter, "add_edges", "neptune.add_edges"),
        ]
        if any(wrapped):
            print("[run_upstream_cognee] backend-timing: wrapped Neptune query/add_nodes/add_edges")
    except Exception as exc:  # observability only
        print(f"[run_upstream_cognee] backend-timing Neptune hook skipped: {exc}", file=sys.stderr)

    # --- Milvus (vector writes) --------------------------------------------
    try:
        from upstream_ext.milvus_adapter import MilvusAdapter
        wrapped = [
            _wrap_async_method(MilvusAdapter, "create_collection", "milvus.create_collection"),
            _wrap_async_method(MilvusAdapter, "create_data_points", "milvus.create_data_points"),
            _wrap_async_method(MilvusAdapter, "index_data_points", "milvus.index_data_points"),
        ]
        if any(wrapped):
            print("[run_upstream_cognee] backend-timing: wrapped Milvus create/index data_points")
    except Exception as exc:  # observability only
        print(f"[run_upstream_cognee] backend-timing Milvus hook skipped: {exc}", file=sys.stderr)

    # --- Postgres (SQLAlchemy pool utilization) ----------------------------
    try:
        from cognee.infrastructure.databases.relational.sqlalchemy.SqlAlchemyAdapter import (
            SQLAlchemyAdapter,
        )
        from sqlalchemy import event

        if not getattr(SQLAlchemyAdapter.__init__, "_pg_pool_timing_patched", False):
            _pool_warn_ratio = float(os.environ.get("COGNEE_PG_POOL_WARN_RATIO", "0.80"))
            _original_init = SQLAlchemyAdapter.__init__

            def _pg_timing_init(self, *args, **kwargs):
                _original_init(self, *args, **kwargs)
                conn_str = args[0] if args else kwargs.get("connection_string", "")
                if not isinstance(conn_str, str) or "postgres" not in conn_str.lower():
                    return
                engine = getattr(self, "engine", None)
                if engine is None:
                    return
                sync_engine = getattr(engine, "sync_engine", engine)
                _hw = {"n": 0}

                @event.listens_for(sync_engine, "checkout")
                def _on_checkout(dbapi_conn, conn_record, conn_proxy):  # noqa: ANN001
                    try:
                        pool = sync_engine.pool
                        checked_out = pool.checkedout()
                        capacity = pool.size() + max(getattr(pool, "_max_overflow", 0), 0)
                        ratio = (checked_out / capacity) if capacity else 0.0
                        if checked_out > _hw["n"] and ratio >= _pool_warn_ratio:
                            _hw["n"] = checked_out
                            logger.warning(
                                "[pg-pool] checked_out=%d capacity=%d ratio=%.2f "
                                "(new high-water; approaching QueuePool limit)",
                                checked_out, capacity, ratio,
                            )
                    except Exception:
                        pass  # never let instrumentation affect checkout

                logger.info("[pg-pool] utilization monitor attached (warn_ratio=%.2f)", _pool_warn_ratio)

            _pg_timing_init._pg_pool_timing_patched = True  # type: ignore[attr-defined]
            # Preserve the sqlite marker so that patch stays idempotent too.
            if getattr(SQLAlchemyAdapter.__init__, "_sqlite_concurrency_patched", False):
                _pg_timing_init._sqlite_concurrency_patched = True  # type: ignore[attr-defined]
            SQLAlchemyAdapter.__init__ = _pg_timing_init  # type: ignore[method-assign]
            print("[run_upstream_cognee] backend-timing: attached Postgres pool-utilization monitor")
    except Exception as exc:  # observability only
        print(f"[run_upstream_cognee] backend-timing Postgres hook skipped: {exc}", file=sys.stderr)


def _apply_parallel_add_data_points_patch() -> None:
    """Overlap the EdgeType embedding with the node-embedding phase in add_data_points.

    Stock cognee (non-hybrid path) stores in two *sequential awaited* phases::

        phase 1:  gather(add_nodes,  index_data_points(nodes))     # node embeds
        phase 2:  gather(add_edges,  index_graph_edges(edges))     # EdgeType embed

    The phase-2 ``index_graph_edges`` only needs the already-computed ``edges``
    list (it embeds distinct relationship names into Milvus) — it does NOT need
    the nodes to be in the graph first. So it can run concurrently with phase 1.
    Only the *graph* writes must stay ordered (``add_nodes`` before ``add_edges``)
    for referential integrity; the Milvus writes are independent.

    This patch launches both vector-index calls together and keeps the graph
    writes ordered::

        vec = gather(index_data_points(nodes), index_graph_edges(edges))
        await add_nodes(nodes); (upserts); await add_edges(edges)
        await vec

    Opt-in via ``COGNEE_PARALLEL_ADDPOINTS=true`` (default OFF). Faithfully mirrors
    the stock non-hybrid path; defers to the original for the hybrid-write path or
    on ANY error (never breaks ingestion). Patches all reference sites: the
    submodule, the ``cognee.tasks.storage`` re-export, and (if already imported)
    ``cognee.api.v1.cognify.cognify`` — so both the routed pipeline (get_default_tasks)
    and code_router pick it up.
    """
    if os.environ.get("COGNEE_PARALLEL_ADDPOINTS", "false").strip().lower() not in (
        "1", "true", "yes", "on",
    ):
        print("[run_upstream_cognee] parallel add_data_points disabled (set COGNEE_PARALLEL_ADDPOINTS=true to enable)")
        return

    try:
        # NOTE: `import cognee.tasks.storage.add_data_points as adp` would bind `adp`
        # to the re-exported *function* (the package __init__ shadows the submodule
        # attribute), not the module. importlib.import_module returns the real module
        # object from sys.modules regardless of the shadowing.
        adp = importlib.import_module("cognee.tasks.storage.add_data_points")
        from cognee.infrastructure.databases.unified.capabilities import EngineCapability
    except Exception as exc:
        print(f"[run_upstream_cognee] parallel add_data_points hook skipped: {exc}", file=sys.stderr)
        return

    _orig = adp.add_data_points
    if getattr(_orig, "_parallel_addpoints_patched", False):
        return

    # Serializes ONLY the fast Postgres relational upserts (nodes/edges) across the
    # concurrently-running per-document add_data_points calls. Under multi-doc cognify
    # the doc pipelines bulk-INSERT into the shared relational edges/nodes tables at
    # the same time and asyncpg raises DeadlockDetectedError (two backends grab
    # ShareLocks in conflicting order). Holding this lock around the relational writes
    # makes them one-at-a-time so the deadlock can't form in the first place; the slow
    # Neptune/Milvus writes stay fully parallel. Created lazily (bound to the running
    # loop on first use) so it works under the custom lifespan loop. _retry_on_deadlock
    # remains a safety net if a deadlock ever slips through.
    _relational_write_lock = asyncio.Lock()

    def _is_deadlock(exc: BaseException) -> bool:
        """True if ``exc`` (or any cause/orig it wraps) is a Postgres deadlock.

        Under concurrent multi-doc cognify the doc pipelines bulk-INSERT into the
        shared relational ``edges``/``nodes`` tables at the same time; asyncpg
        raises ``DeadlockDetectedError`` (wrapped by SQLAlchemy). Detected by
        type-name / message so we don't hard-import asyncpg.
        """
        seen: set[int] = set()
        cur: BaseException | None = exc
        while cur is not None and id(cur) not in seen:
            seen.add(id(cur))
            if "Deadlock" in type(cur).__name__:
                return True
            if "deadlock detected" in str(cur).lower():
                return True
            cur = getattr(cur, "orig", None) or cur.__cause__
        return False

    async def _retry_on_deadlock(make_coro, *, what: str, attempts: int = 3, base_delay: float = 0.5):
        """Await ``make_coro()``; on a Postgres deadlock, roll-forward retry.

        A deadlock is transient: the loser's transaction is rolled back and the
        write can simply be replayed (the INSERTs are ``ON CONFLICT DO NOTHING``,
        so retries are idempotent). Only the failed *relational* write is retried
        — the Milvus embeddings and Neptune graph writes are NOT redone, which is
        the whole point (the old outer fallback re-embedded everything). Any
        non-deadlock error propagates to the outer handler → stock fallback.
        """
        for attempt in range(1, attempts + 1):
            try:
                return await make_coro()
            except Exception as exc:  # noqa: BLE001
                if not _is_deadlock(exc) or attempt >= attempts:
                    raise
                # exponential backoff + jitter so two deadlocked docs don't
                # re-collide in lockstep on the retry.
                delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, base_delay)
                try:
                    adp.logger.warning(
                        "[parallel-addpoints] %s hit Postgres deadlock "
                        "(attempt %d/%d); retrying in %.2fs (no re-embed)",
                        what, attempt, attempts, delay,
                    )
                except Exception:
                    pass
                await asyncio.sleep(delay)

    async def _parallel_add_data_points(data_points, custom_edges=None, embed_triplets=False, ctx=None):
        try:
            # Validate exactly like stock; anything unusual → stock.
            if not isinstance(data_points, list) or not all(
                isinstance(dp, adp.DataPoint) for dp in data_points
            ):
                return await _orig(
                    data_points, custom_edges=custom_edges, embed_triplets=embed_triplets, ctx=ctx
                )

            user = ctx.user if ctx else None
            data_item = ctx.data_item if ctx else None
            dataset = ctx.dataset if ctx else None

            nodes: list = []
            edges: list = []
            added_nodes: dict = {}
            added_edges: dict = {}
            visited_properties: dict = {}

            results = await asyncio.gather(
                *[
                    adp.get_graph_from_model(
                        dp,
                        added_nodes=added_nodes,
                        added_edges=added_edges,
                        visited_properties=visited_properties,
                    )
                    for dp in data_points
                ]
            )
            for result_nodes, result_edges in results:
                nodes.extend(result_nodes)
                edges.extend(result_edges)

            nodes, edges = adp.deduplicate_nodes_and_edges(nodes, edges)
            edges = adp.ensure_default_edge_properties(edges)

            unified = await adp.get_unified_engine()
            graph_engine = unified.graph
            vector_engine = unified.vector

            # Hybrid write path fuses node/edge vectors into the graph write — not
            # our target and different semantics → defer to stock.
            if unified.has_capability(EngineCapability.HYBRID_WRITE):
                return await _orig(
                    data_points, custom_edges=custom_edges, embed_triplets=embed_triplets, ctx=ctx
                )

            # KEY CHANGE: both Milvus vector writes launched together (node embeds
            # + EdgeType embeds), overlapping what stock runs as two phases.
            vector_task = asyncio.gather(
                adp.index_data_points(
                    [node.model_copy(deep=True) for node in nodes], vector_engine=vector_engine
                ),
                adp.index_graph_edges(edges, vector_engine=vector_engine),
            )

            # Graph writes stay strictly ordered (nodes before edges).
            await graph_engine.add_nodes(nodes)

            if user and dataset and data_item:
                # One doc at a time through the shared relational tables → no deadlock.
                async with _relational_write_lock:
                    await _retry_on_deadlock(
                        lambda: adp.upsert_nodes(
                            nodes, tenant_id=user.tenant_id, user_id=user.id,
                            dataset_id=dataset.id, data_id=data_item.id,
                        ),
                        what="upsert_nodes",
                    )
                    await _retry_on_deadlock(
                        lambda: adp.upsert_edges(
                            edges, tenant_id=user.tenant_id, user_id=user.id,
                            dataset_id=dataset.id, data_id=data_item.id,
                        ),
                        what="upsert_edges",
                    )

            await graph_engine.add_edges(edges)
            await vector_task

            # custom_edges: mirror stock (non-hybrid) behavior.
            if isinstance(custom_edges, list) and custom_edges:
                custom_edges = adp.ensure_default_edge_properties(custom_edges)
                await asyncio.gather(
                    graph_engine.add_edges(custom_edges),
                    adp.index_graph_edges(custom_edges, vector_engine=vector_engine),
                )
                if user and dataset and data_item:
                    async with _relational_write_lock:
                        await _retry_on_deadlock(
                            lambda: adp.upsert_edges(
                                custom_edges, tenant_id=user.tenant_id, user_id=user.id,
                                dataset_id=dataset.id, data_id=data_item.id,
                            ),
                            what="upsert_edges(custom)",
                        )
                edges.extend(custom_edges)

            if embed_triplets:
                triplets = adp._create_triplets_from_graph(nodes, edges)
                if triplets:
                    await adp.index_data_points(triplets, vector_engine=vector_engine)
                    adp.logger.info(
                        f"Created and indexed {len(triplets)} triplets from graph structure"
                    )

            return data_points
        except Exception as exc:
            # Never let the optimization break ingestion — fall back to stock.
            try:
                adp.logger.warning(
                    "[parallel-addpoints] fell back to stock add_data_points: %s", exc
                )
            except Exception:
                pass
            return await _orig(
                data_points, custom_edges=custom_edges, embed_triplets=embed_triplets, ctx=ctx
            )

    _parallel_add_data_points._parallel_addpoints_patched = True  # type: ignore[attr-defined]
    _parallel_add_data_points.__name__ = "add_data_points"
    _parallel_add_data_points.__wrapped__ = _orig  # type: ignore[attr-defined]

    # Preserve the @task_summary decorator so pipeline telemetry is unchanged.
    try:
        patched = adp.task_summary("Stored {n} data point(s)")(_parallel_add_data_points)
        patched._parallel_addpoints_patched = True  # type: ignore[attr-defined]
    except Exception:
        patched = _parallel_add_data_points

    # Patch every reference site (see docstring).
    adp.add_data_points = patched
    try:
        import cognee.tasks.storage as _storage_pkg
        setattr(_storage_pkg, "add_data_points", patched)
    except Exception:
        pass
    _cognify_mod = sys.modules.get("cognee.api.v1.cognify.cognify")
    if _cognify_mod is not None:
        setattr(_cognify_mod, "add_data_points", patched)

    print(
        "[run_upstream_cognee] parallel add_data_points ENABLED "
        "(EdgeType embed overlaps node-embed phase; graph writes stay ordered; "
        "COGNEE_PARALLEL_ADDPOINTS=true)"
    )


def _apply_fast_index_data_points_patch() -> None:
    """Two network-independent wins inside ``tasks/storage/index_data_points.py``.

    Stock ``index_data_points`` has two avoidable serial costs:

      1. **Serial collection creation.** For each new (type, field) it does
         ``await vector_engine.create_vector_index(...)`` *inside the build loop*
         (line 47). With the 5 node collections (Entity_name, EntityType_name,
         TextSummary_text, DocumentChunk_text, TextDocument_name) that's up to 5
         round-trips to Milvus one-after-another before a single embedding starts.
      2. **Hardcoded ``asyncio.Semaphore(4)``** (line 55) throttles concurrent
         embedding batches to 4 even when ``EMBEDDING_MAX_CONCURRENCY`` allows more,
         so the 5th collection's batch waits a full round.

    This patch rewrites the function faithfully but:
      * gathers **all** ``create_vector_index`` calls concurrently (distinct
        collections are independent — safe to create in parallel), and
      * sizes the semaphore to ``COGNEE_INDEX_MAX_CONCURRENCY`` (falls back to
        ``EMBEDDING_MAX_CONCURRENCY``, then 10) instead of the constant 4.

    Opt-in via ``COGNEE_FAST_INDEX_DATAPOINTS=true`` (default OFF). On ANY error it
    falls back to the stock implementation — never breaks indexing. Patches the
    submodule attr, the ``add_data_points`` imported name (so the parallel-addpoints
    path and stock path both pick it up), and the ``cognee.tasks.storage`` re-export.
    """
    if os.environ.get("COGNEE_FAST_INDEX_DATAPOINTS", "false").strip().lower() not in (
        "1", "true", "yes", "on",
    ):
        print("[run_upstream_cognee] fast index_data_points disabled (set COGNEE_FAST_INDEX_DATAPOINTS=true to enable)")
        return

    try:
        idp = importlib.import_module("cognee.tasks.storage.index_data_points")
    except Exception as exc:
        print(f"[run_upstream_cognee] fast index_data_points hook skipped: {exc}", file=sys.stderr)
        return

    if getattr(idp.index_data_points, "_fast_index_patched", False):
        return

    _orig = idp.index_data_points

    try:
        _conc = int(
            os.environ.get(
                "COGNEE_INDEX_MAX_CONCURRENCY",
                os.environ.get("EMBEDDING_MAX_CONCURRENCY", "10"),
            )
        )
    except ValueError:
        _conc = 10
    if _conc < 1:
        _conc = 1

    async def _fast_index_data_points(data_points, vector_engine=None):
        try:
            ve = vector_engine or idp.get_vector_engine()

            data_points_by_type = {}
            pending_indexes = []  # unique (type_name, field_name) needing a collection

            for data_point in data_points:
                if not hasattr(data_point, "metadata") or not data_point.metadata:
                    continue

                type_name = type(data_point).__name__

                for field_name in data_point.metadata["index_fields"]:
                    if getattr(data_point, field_name, None) is None:
                        continue

                    if type_name not in data_points_by_type:
                        data_points_by_type[type_name] = {}

                    if field_name not in data_points_by_type[type_name]:
                        data_points_by_type[type_name][field_name] = []
                        pending_indexes.append((type_name, field_name))

                    indexed = data_point.model_copy()
                    indexed.metadata["index_fields"] = [field_name]
                    data_points_by_type[type_name][field_name].append(indexed)

            # KEY CHANGE 1: create all collections concurrently (stock does these serially).
            if pending_indexes:
                await asyncio.gather(
                    *[ve.create_vector_index(t, f) for (t, f) in pending_indexes]
                )

            batch_size = ve.embedding_engine.get_batch_size()
            # KEY CHANGE 2: semaphore sized to embedding concurrency, not the constant 4.
            semaphore = asyncio.Semaphore(_conc)

            async def _index_batch(type_name, field_name, batch):
                async with semaphore:
                    await ve.index_data_points(type_name, field_name, batch)

            tasks = []
            for type_name, fields in data_points_by_type.items():
                for field_name, points in fields.items():
                    for i in range(0, len(points), batch_size):
                        batch = points[i : i + batch_size]
                        tasks.append(
                            asyncio.create_task(_index_batch(type_name, field_name, batch))
                        )

            await asyncio.gather(*tasks)
            return data_points
        except Exception as exc:
            try:
                idp.logger.warning("[fast-index] fell back to stock index_data_points: %s", exc)
            except Exception:
                pass
            return await _orig(data_points, vector_engine=vector_engine)

    _fast_index_data_points._fast_index_patched = True  # type: ignore[attr-defined]
    _fast_index_data_points.__name__ = "index_data_points"
    _fast_index_data_points.__wrapped__ = _orig  # type: ignore[attr-defined]

    idp.index_data_points = _fast_index_data_points
    try:
        _adp = importlib.import_module("cognee.tasks.storage.add_data_points")
        setattr(_adp, "index_data_points", _fast_index_data_points)
    except Exception:
        pass
    try:
        import cognee.tasks.storage as _storage_pkg
        setattr(_storage_pkg, "index_data_points", _fast_index_data_points)
    except Exception:
        pass

    print(
        "[run_upstream_cognee] fast index_data_points ENABLED "
        f"(parallel collection creation; semaphore={_conc}; COGNEE_FAST_INDEX_DATAPOINTS=true)"
    )


def _apply_max_chunk_tokens_patch() -> None:
    """Cap chunk size so the biggest chunk (and its LLM extraction) is smaller.

    The routed pipeline calls ``get_default_tasks`` with ``chunk_size=None``, so
    ``extract_chunks_from_documents`` uses ``chunk_size or get_max_chunk_tokens()``.
    Stock ``get_max_chunk_tokens()`` returns ``min(embedding_max, llm_max/2)`` —
    ~4096 for the local stack — so a 20 KB doc becomes only ~3 chunks and one chunk
    turns into a 100+ node monster whose single LLM call sets the extraction wall.

    Extraction latency scales with the number of output items per call, and per-doc
    the chunks run concurrently. Smaller ``max_chunk_tokens`` -> more, smaller chunks
    -> the *largest* chunk is smaller -> shorter critical-path LLM completion.

    Set ``COGNEE_MAX_CHUNK_TOKENS`` (e.g. 1024) to cap it. Unset/empty = stock
    behavior. Wraps ``get_max_chunk_tokens`` and returns ``min(stock, cap)`` so we
    never *raise* the limit past what the engines support. Patches the utils module,
    the ``cognee.infrastructure.llm`` re-export (bound into cognify at import), and
    the cognify module if already imported.
    """
    raw = os.environ.get("COGNEE_MAX_CHUNK_TOKENS", "").strip()
    if not raw:
        print("[run_upstream_cognee] max chunk tokens cap disabled (set COGNEE_MAX_CHUNK_TOKENS=<int> to enable)")
        return
    try:
        cap = int(raw)
    except ValueError:
        print(f"[run_upstream_cognee] COGNEE_MAX_CHUNK_TOKENS invalid ({raw!r}); ignoring", file=sys.stderr)
        return
    if cap < 1:
        return

    try:
        util = importlib.import_module("cognee.infrastructure.llm.utils")
    except Exception as exc:
        print(f"[run_upstream_cognee] max chunk tokens hook skipped: {exc}", file=sys.stderr)
        return

    _orig = util.get_max_chunk_tokens
    if getattr(_orig, "_max_chunk_patched", False):
        return

    def _capped_get_max_chunk_tokens():
        try:
            base = _orig()
        except Exception:
            base = cap
        return min(base, cap) if base else cap

    _capped_get_max_chunk_tokens._max_chunk_patched = True  # type: ignore[attr-defined]
    _capped_get_max_chunk_tokens.__name__ = "get_max_chunk_tokens"
    _capped_get_max_chunk_tokens.__wrapped__ = _orig  # type: ignore[attr-defined]

    util.get_max_chunk_tokens = _capped_get_max_chunk_tokens
    try:
        import cognee.infrastructure.llm as _llm_pkg
        setattr(_llm_pkg, "get_max_chunk_tokens", _capped_get_max_chunk_tokens)
    except Exception:
        pass
    _cog = sys.modules.get("cognee.api.v1.cognify.cognify")
    if _cog is not None:
        setattr(_cog, "get_max_chunk_tokens", _capped_get_max_chunk_tokens)

    print(f"[run_upstream_cognee] max chunk tokens CAPPED at {cap} (COGNEE_MAX_CHUNK_TOKENS)")


def _apply_perf_tune_master_switch() -> None:
    """Single ON/OFF master toggle for the network-independent perf levers.

    Set ``COGNEE_PERF_TUNE=true`` to flip ALL of the following at once (each still
    reads its own env var, so any explicit override wins via ``setdefault``):

      * ``COGNEE_PARALLEL_ADDPOINTS=true``   — overlap EdgeType embed w/ node embed
      * ``COGNEE_FAST_INDEX_DATAPOINTS=true``— parallel collection creation + wider semaphore
      * ``COGNEE_NEPTUNE_MAX_POOL=50``       — more boto sockets (multi-doc pool thrash)
      * ``COGNEE_MAX_CHUNK_TOKENS=1024``     — smaller max chunk -> shorter extraction critical path
      * ``COGNEE_SKIP_EXISTING_EDGE_LOOKUP=true`` — drop the per-doc Neptune
        ``has_edges`` round-trip off the graph-branch critical path (MERGE stays idempotent)
      * ``GRAPH_PROMPT_PATH=<.../generate_graph_prompt_fast.txt>`` — leaner extraction
        prompt (fewer, deduped nodes/edges; no output-format meta-wording that broke Bedrock)

    Default OFF: the individual levers keep their own defaults/flags, so the two
    runs you need are simply ``COGNEE_PERF_TUNE=true`` (all ON) vs unset (all OFF).
    Must run BEFORE the individual patch registrations so they observe the env.
    """
    if os.environ.get("COGNEE_PERF_TUNE", "false").strip().lower() not in (
        "1", "true", "yes", "on",
    ):
        print("[run_upstream_cognee] COGNEE_PERF_TUNE OFF — perf levers use their own flags/defaults")
        return

    defaults = {
        "COGNEE_PARALLEL_ADDPOINTS": "true",
        "COGNEE_FAST_INDEX_DATAPOINTS": "true",
        "COGNEE_NEPTUNE_MAX_POOL": "50",
        # 2048 (not 1024): 1024 over-fragmented a table-heavy doc (3->11 chunks),
        # which INFLATED the dedup'd graph (131->225 entities, 163->256 edge-types)
        # and pushed the EdgeType embedding in add_data_points from 26s->124s — the
        # extraction win got paid back in storage. 2048 keeps ~5-6 chunks: most of the
        # extraction win, far less graph inflation. Override explicitly to experiment.
        "COGNEE_MAX_CHUNK_TOKENS": "2048",
        # Skip the per-doc Neptune has_edges dedup round-trip (4-9s each, serial on
        # the graph-branch critical path). Safe: edges MERGE idempotently downstream.
        "COGNEE_SKIP_EXISTING_EDGE_LOOKUP": "true",
    }
    for k, v in defaults.items():
        os.environ.setdefault(k, v)

    if not os.environ.get("GRAPH_PROMPT_PATH"):
        prompt_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "prompts",
            "generate_graph_prompt_fast.txt",
        )
        if os.path.isfile(prompt_path):
            os.environ["GRAPH_PROMPT_PATH"] = prompt_path
        else:
            print(f"[run_upstream_cognee] perf-tune: leaner prompt not found at {prompt_path}", file=sys.stderr)

    summary = ", ".join(
        f"{k}={os.environ.get(k)}" for k in list(defaults) + ["GRAPH_PROMPT_PATH"]
    )
    print(f"[run_upstream_cognee] COGNEE_PERF_TUNE ON -> {summary}")


def _apply_neptune_pool_size_patch() -> None:
    """Raise the botocore connection-pool size for the Neptune Analytics client.

    The Neptune driver builds its boto client with ``Config(user_agent_appid="Cognee")``
    which inherits botocore's **default ``max_pool_connections=10``**. Under
    multi-doc cognify (each doc × ``GRAPH_UPSERT_MAX_CONCURRENCY`` concurrent edge
    upserts) that pool saturates — the Case 1b symptom
    ``Connection pool is full, discarding connection: ... pool size: 10`` — and
    ``neptune.query`` latency climbs as calls queue for a free connection.

    This injects ``max_pool_connections`` (env ``COGNEE_NEPTUNE_MAX_POOL``, default
    50) into every ``Config`` built inside the neptune adapter module, by swapping
    the module-level ``Config`` symbol for a subclass that defaults the pool size.
    Purely additive (more sockets) — no behavior change beyond concurrency.
    """
    try:
        pool = int(os.environ.get("COGNEE_NEPTUNE_MAX_POOL", "50"))
    except ValueError:
        pool = 50
    if pool < 1:
        pool = 1

    try:
        import cognee.infrastructure.databases.graph.neptune_driver.adapter as _nadapter
        from botocore.config import Config as _BotoConfig
    except Exception as exc:
        print(f"[run_upstream_cognee] neptune pool-size hook skipped: {exc}", file=sys.stderr)
        return

    if getattr(_nadapter.Config, "_neptune_pool_patched", False):
        return

    class _PooledConfig(_BotoConfig):
        _neptune_pool_patched = True

        def __init__(self, *args, **kwargs):
            kwargs.setdefault("max_pool_connections", pool)
            super().__init__(*args, **kwargs)

    _nadapter.Config = _PooledConfig  # type: ignore[assignment]
    print(
        f"[run_upstream_cognee] Neptune boto max_pool_connections={pool} "
        f"(was default 10; override via COGNEE_NEPTUNE_MAX_POOL) — fixes multi-doc pool thrash"
    )


def _apply_lean_graph_schema_patch() -> None:
    """Shrink the LLM-facing graph schema to cut ``relationship_extraction`` latency.

    Timing showed ``relationship_extraction`` is the dominant cognify cost and it
    is driven by **LLM completion-token volume**, not prompt length. The stock
    ``KnowledgeGraph``/``Node`` schema forces the model to emit a free-text
    ``description`` for EVERY node (50-150 nodes/chunk); those descriptions are the
    bulk of the generated tokens.

    This patch intercepts ``extract_content_graph`` and, ONLY for the default
    ``KnowledgeGraph`` response model, swaps in a lean model that DROPS the
    per-node ``description`` field entirely — so the model never generates it —
    then rehydrates the result back into the stock ``KnowledgeGraph`` with
    ``description=""``. Every downstream consumer (edge filtering,
    ``integrate_chunk_graphs``, ``expand_with_nodes_and_edges`` reading
    ``node.description``, isinstance checks) therefore sees the exact types and
    shapes it expects — the only observable change is that entity descriptions
    are empty (a deliberate quality/latency trade-off).

    Unlike the prompt-tuning approach (``generate_graph_prompt_fast.txt``), this
    does NOT touch the tool-call schema's array typing, so it does not
    destabilize structured output (no ``InstructorRetryException``).

    Opt-in via ``COGNEE_LEAN_GRAPH_SCHEMA=true`` (default OFF). Custom user
    ``graph_model`` schemas pass through untouched, and ANY error falls back to
    stock extraction — never breaks ingestion. Rebinds every already-imported
    reference site so both the routed pipeline and code paths pick it up.
    """
    if os.environ.get("COGNEE_LEAN_GRAPH_SCHEMA", "false").strip().lower() not in (
        "1", "true", "yes", "on",
    ):
        print(
            "[run_upstream_cognee] lean graph schema disabled "
            "(set COGNEE_LEAN_GRAPH_SCHEMA=true to enable)"
        )
        return

    try:
        from typing import List
        from pydantic import BaseModel, Field
        import cognee.shared.data_models as _dm
        _ecg_mod = importlib.import_module(
            "cognee.infrastructure.llm.extraction.knowledge_graph.extract_content_graph"
        )
    except Exception as exc:
        print(f"[run_upstream_cognee] lean graph schema hook skipped: {exc}", file=sys.stderr)
        return

    if getattr(_ecg_mod.extract_content_graph, "_lean_schema_patched", False):
        return

    KnowledgeGraph = _dm.KnowledgeGraph
    Node = _dm.Node
    Edge = _dm.Edge
    _orig_ecg = _ecg_mod.extract_content_graph

    # Lean models: identical to stock KnowledgeGraph EXCEPT the per-node
    # ``description`` field is removed, so the LLM is never asked to write it.
    #
    # NB: the class NAMES matter. instructor derives the LLM *tool name* from the
    # response model's ``__name__``. Bedrock (via the LiteLLM proxy) requires tool
    # names to start with a LETTER — a leading underscore (``_LeanKnowledgeGraph``)
    # gets sanitized in the tools array but NOT in ``toolChoice.name``, yielding
    # "The tool _LeanKnowledgeGraph ... is not defined in tools." So we reuse the
    # exact proven stock names (Node / Edge / KnowledgeGraph); these are local
    # response-model classes only — downstream we convert to cognee's real types.
    class LeanNode(BaseModel):
        """Node in a knowledge graph."""

        id: str
        name: str = ""
        type: str

    class LeanEdge(BaseModel):
        """Edge in a knowledge graph."""

        source_node_id: str
        target_node_id: str
        relationship_name: str

    class LeanKnowledgeGraph(BaseModel):
        """Knowledge graph."""

        nodes: List[LeanNode] = Field(default_factory=list)
        edges: List[LeanEdge] = Field(default_factory=list)

    # Match the stock tool name exactly so Bedrock's toolChoice validation passes.
    LeanKnowledgeGraph.__name__ = "KnowledgeGraph"
    LeanKnowledgeGraph.__qualname__ = "KnowledgeGraph"

    async def _lean_extract_content_graph(content, response_model, custom_prompt=None, **kwargs):
        # Only reshape the DEFAULT KnowledgeGraph; custom user schemas pass through.
        if response_model is not KnowledgeGraph:
            return await _orig_ecg(content, response_model, custom_prompt=custom_prompt, **kwargs)
        try:
            lean = await _orig_ecg(
                content, LeanKnowledgeGraph, custom_prompt=custom_prompt, **kwargs
            )
            # Rehydrate into the stock KnowledgeGraph so ALL downstream code sees
            # the exact types it expects (Node.description is required upstream,
            # so it must be present — we set it empty).
            nodes = [Node(id=n.id, name=n.name, type=n.type, description="") for n in lean.nodes]
            edges = [
                Edge(
                    source_node_id=e.source_node_id,
                    target_node_id=e.target_node_id,
                    relationship_name=e.relationship_name,
                )
                for e in lean.edges
            ]
            return KnowledgeGraph(nodes=nodes, edges=edges)
        except Exception as exc:
            # Never let the optimization break extraction — fall back to stock.
            print(
                f"[run_upstream_cognee] [lean-schema] fell back to stock "
                f"extract_content_graph: {exc}",
                file=sys.stderr,
            )
            return await _orig_ecg(content, response_model, custom_prompt=custom_prompt, **kwargs)

    _lean_extract_content_graph._lean_schema_patched = True  # type: ignore[attr-defined]
    _lean_extract_content_graph.__wrapped__ = _orig_ecg  # type: ignore[attr-defined]
    _lean_extract_content_graph.__name__ = "extract_content_graph"

    # Rebind every reference site that captured the symbol by value at import
    # time (``from ... import extract_content_graph``). Patching only the source
    # module would miss callers that already bound the old function.
    _ecg_mod.extract_content_graph = _lean_extract_content_graph
    for _modname in (
        "cognee.infrastructure.llm.extraction",
        "cognee.tasks.graph.extract_graph_from_data",
        "cognee.tasks.graph.extract_graph_from_code",
    ):
        _m = sys.modules.get(_modname)
        if _m is not None and hasattr(_m, "extract_content_graph"):
            setattr(_m, "extract_content_graph", _lean_extract_content_graph)

    print(
        "[run_upstream_cognee] lean graph schema ENABLED "
        "(Node.description dropped from LLM extraction schema; rehydrated as \"\" "
        "downstream; COGNEE_LEAN_GRAPH_SCHEMA=true)"
    )


def _apply_skip_existing_edge_lookup_patch() -> None:
    """Skip the per-document ``retrieve_existing_edges`` Neptune round-trip.

    ``integrate_chunk_graphs`` (inside ``extract_graph_from_data``) calls
    ``retrieve_existing_edges`` before ``expand_with_nodes_and_edges``. That call
    is a single ``graph_engine.has_edges(...)`` query — logged as the
    ``existing_edge_lookup`` substage — and against Neptune Analytics it runs an
    ``UNWIND`` of every candidate edge (structural + graph edges) doing an
    ``id()`` point-lookup each, scanning the shared graph. In the multi-doc runs
    it cost **4–9s per document** and sits **serially on the graph branch's
    critical path** (expand needs its result), while also consuming shared
    Neptune query capacity that competes with the concurrent ``add_edges`` /
    ``add_nodes`` writes.

    Its ONLY purpose is to pre-populate ``existing_edges_map`` so
    ``expand_with_nodes_and_edges`` doesn't re-append an edge that already exists.
    But every backend persists edges with an **idempotent ``MERGE`` (ON
    CREATE / ON MATCH)** — Neptune's ``add_edges`` (and the partition adapter's)
    and the relational upsert are ``ON CONFLICT DO NOTHING``. So *not* deduping
    up-front cannot create duplicate edges:

      * **Fresh cognify** (the graph-build workflow): the map is empty anyway —
        nothing to dedupe — so skipping the query is **behavior-neutral** and pure
        latency win.
      * **Re-cognify of a populated dataset**: already-present edges get
        re-emitted and re-``MERGE``d (a no-op update) and their distinct
        relationship-names get re-embedded once — i.e. some **redundant but
        idempotent** work, never incorrect data.

    Replaces ``retrieve_existing_edges`` with an async no-op returning ``{}`` at
    every reference site. Opt-in via ``COGNEE_SKIP_EXISTING_EDGE_LOOKUP=true``
    (also flipped on by ``COGNEE_PERF_TUNE``). Registered BEFORE substage-timing
    so the ``existing_edge_lookup`` line still prints (now ~0.00s) as proof.
    Reversible by unsetting the flag + restart.
    """
    if os.environ.get("COGNEE_SKIP_EXISTING_EDGE_LOOKUP", "false").strip().lower() not in (
        "1", "true", "yes", "on",
    ):
        print(
            "[run_upstream_cognee] existing-edge-lookup ENABLED (stock dedup; "
            "set COGNEE_SKIP_EXISTING_EDGE_LOOKUP=true to skip the per-doc Neptune has_edges round-trip)"
        )
        return

    async def _noop_retrieve_existing_edges(*_args, **_kwargs):
        # Empty map => expand_with_nodes_and_edges treats every edge as new;
        # idempotent MERGE / ON CONFLICT DO NOTHING downstream prevents duplicates.
        return {}

    _noop_retrieve_existing_edges._skip_existing_edge_lookup = True  # type: ignore[attr-defined]

    patched_sites = []
    # Source module, package re-export, and the hot call-site module. The call in
    # integrate_chunk_graphs resolves the bare name against
    # ``extract_graph_from_data``'s module globals, so that binding is the one that
    # actually matters; the others are rebound for completeness/consistency.
    for _modname, _attr in (
        ("cognee.modules.graph.utils.retrieve_existing_edges", "retrieve_existing_edges"),
        ("cognee.modules.graph.utils", "retrieve_existing_edges"),
        ("cognee.tasks.graph.extract_graph_from_data", "retrieve_existing_edges"),
    ):
        try:
            _m = importlib.import_module(_modname)
        except Exception:  # noqa: BLE001 — best-effort; absence of a site is fine
            _m = sys.modules.get(_modname)
        if _m is not None and hasattr(_m, _attr):
            setattr(_m, _attr, _noop_retrieve_existing_edges)
            patched_sites.append(_modname)

    if not patched_sites:
        print(
            "[run_upstream_cognee] skip-existing-edge-lookup: no reference site found — "
            "skipped (stock dedup retained)",
            file=sys.stderr,
        )
        return

    print(
        "[run_upstream_cognee] existing-edge-lookup SKIPPED "
        "(COGNEE_SKIP_EXISTING_EDGE_LOOKUP=true): per-doc Neptune has_edges round-trip "
        "removed from the graph-branch critical path; edges still MERGE'd idempotently "
        f"(rebound {len(patched_sites)} site(s))"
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

    # Cognify performance instrumentation + summarization offload. All run here
    # (after the embedding + milvus/neptune adapter patches) so stage-timing wraps
    # the *final* embed_text and backend-timing wraps the *final* adapter classes.
    #   * stage-timing    — per-stage cognify wall-clock (classify/chunk/extract/store)
    #   * summary-fast    — route per-chunk summaries to FAST_LLM_MODEL (Haiku),
    #                       graph extraction stays on the main LLM_MODEL (Sonnet)
    #   * substage-timing — break extract_graph_and_summarize into its internals
    #   * backend-timing  — per-backend Neptune/Milvus call time + Postgres pool
    # All observational except summary-fast; master switch COGNEE_STAGE_TIMING=false.
    _apply_perf_tune_master_switch()             # ONE toggle (COGNEE_PERF_TUNE) that flips all levers below
    _apply_stage_timing_patch()
    _apply_summary_fast_model_patch()            # summaries -> FAST_LLM_MODEL, extraction stays main
    _apply_skip_existing_edge_lookup_patch()     # opt-in: drop per-doc Neptune has_edges (MERGE stays idempotent) — BEFORE substage-timing so it still logs ~0.00s
    _apply_substage_timing_patch()               # extract_graph_and_summarize internals breakdown
    _apply_backend_timing_patch()                # per-backend: Neptune / Milvus / Postgres pool
    _apply_parallel_add_data_points_patch()      # opt-in: overlap EdgeType embed w/ node-embed phase
    _apply_fast_index_data_points_patch()        # opt-in: parallel Milvus collection creation + wider semaphore
    _apply_max_chunk_tokens_patch()              # opt-in: cap chunk size -> shorter extraction critical path
    _apply_neptune_pool_size_patch()             # raise boto max_pool_connections (multi-doc pool thrash)
    _apply_lean_graph_schema_patch()             # opt-in: drop Node.description from LLM extraction schema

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
