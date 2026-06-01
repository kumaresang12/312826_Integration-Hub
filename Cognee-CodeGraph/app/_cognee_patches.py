"""Cognee SDK patches needed for Cognee-CodeGraph.

This is the smaller cousin of ``Cognee-Migration/app/_cognee_patches``:
the migrate-table SQL-quoting workaround isn't relevant here, but two
LiteLLM-side fixes very much are.

1. **``dimensions`` strip** — Cognee runs the
   ``LiteLLMEmbeddingEngine`` to embed every node we ingest, and that
   engine always forwards ``dimensions=<embed_dim>`` to
   ``litellm.aembedding``. LiteLLM's OpenAI-compat validator rejects
   the kwarg for any model that isn't ``text-embedding-3``-family
   (which includes every Bedrock-hosted Cohere model we use). We
   strip the kwarg ourselves before LiteLLM gets to see it.

2. **Per-input truncation** — Bedrock's
   ``cohere.embed-multilingual-v3`` (and the English variant) front-
   end enforces a hard ``maxLength: 2048`` characters on every entry
   in the ``texts`` array. Anything over that is refused outright
   with ``BedrockException: Context Window Error`` — Bedrock does NOT
   auto-truncate. Source files in real repos routinely produce
   ``FunctionDefinition.source_code`` or
   ``TextSummary.text`` longer than 2 KB. We pre-truncate each input
   string here so the embedding call always lands inside Cohere's
   window. Truncation is logged (count + original max length) so
   operators can see when it's biting.

Both patches are intentionally idempotent — a marker attribute on the
wrapped callable prevents double-wrapping when ``apply_all`` is
invoked more than once per process (boot + startup hook).
"""

from __future__ import annotations

import inspect
import logging
from typing import Any

logger = logging.getLogger(__name__)
_MIGRATIONS_READY = False


def apply_all() -> None:
    """Apply boot-time patches this process needs.

    Order matters:

    1. Upstream env loader runs FIRST so cognee picks up
       ``DB_PROVIDER=postgres`` (and the storage roots) before any
       cognee config singleton is constructed.
    2. The truncation wrapper sits OUTSIDE the dimensions one so when
       an inbound call arrives we first shrink the inputs and then
       strip the unsupported kwarg before delegating to the real
       ``litellm.*embedding``.
    """
    _load_upstream_cognee_env()
    _normalize_llm_env_secrets()
    _align_llm_embedding_env()
    _apply_litellm_dimensions_patch()
    _apply_litellm_bedrock_cohere_embedding_types_patch()
    _apply_tiktoken_model_fallback_patch()
    _apply_litellm_truncate_patch()
    _apply_litellm_empty_message_patch()


async def ensure_cognee_startup_migrations() -> None:
    """Run Cognee startup migrations once per process.

    CodeGraph uses the SDK directly (no ``cognee --serve`` process), so
    Cognee's auth tables may be missing in a brand-new Postgres DB unless
    we trigger the startup migration flow ourselves.
    """
    global _MIGRATIONS_READY
    if _MIGRATIONS_READY:
        return

    _apply_alembic_fresh_db_guards()
    _patch_cognee_run_migrations_inprocess()

    try:
        from cognee.run_migrations import run_startup_migrations
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "[PATCH/DB] Could not import cognee startup migrations: %s",
            exc,
        )
        return

    logger.info("[PATCH/DB] Running cognee startup migrations...")
    result = run_startup_migrations()
    if inspect.isawaitable(result):
        await result
    _MIGRATIONS_READY = True
    logger.info("[PATCH/DB] Cognee startup migrations completed.")


def _apply_alembic_fresh_db_guards() -> None:
    """Guard known Cognee migrations that fail on fresh Postgres DBs.

    We patch Alembic's Python loader so when these migration files are
    imported we replace ``upgrade()`` with a guarded variant:
    - ``ab7e313804ae_permission_system_rework.py``: skip if ``acls``
      table does not exist yet.
    - ``1d0bb7fede17_add_pipeline_run_status.py``: skip if enum type
      ``pipelinerunstatus`` does not exist yet.
    """
    try:
        from alembic import util as _alembic_util
        from alembic.util import pyfiles as _pyfiles
    except Exception as exc:  # noqa: BLE001
        logger.warning("[PATCH/DB] Alembic not importable for guard patch: %s", exc)
        return

    if getattr(_pyfiles.load_python_file, "_codegraph_freshdb_patched", False):
        return

    _original_load = _pyfiles.load_python_file

    def _patched_load(dir_: Any, filename: Any) -> Any:
        module = _original_load(dir_, filename)
        name = str(filename).replace("\\", "/").rsplit("/", 1)[-1]
        if name == "ab7e313804ae_permission_system_rework.py":
            _wrap_acl_permission_rework(module)
        elif name == "1d0bb7fede17_add_pipeline_run_status.py":
            _wrap_pipeline_status_enum_migration(module)
        return module

    def _wrap_acl_permission_rework(module: Any) -> None:
        original_upgrade = getattr(module, "upgrade", None)
        if original_upgrade is None or getattr(original_upgrade, "_codegraph_wrapped", False):
            return

        import sqlalchemy as sa  # noqa: WPS433
        from alembic import op  # noqa: WPS433

        def _safe_upgrade() -> None:
            conn = op.get_bind()
            inspector = sa.inspect(conn)
            if not inspector.has_table("acls"):
                logger.info(
                    "[PATCH/DB] Skipping ab7e313804ae: table 'acls' does not exist yet (fresh DB)."
                )
                return
            original_upgrade()

        _safe_upgrade._codegraph_wrapped = True  # type: ignore[attr-defined]
        module.upgrade = _safe_upgrade

    def _wrap_pipeline_status_enum_migration(module: Any) -> None:
        original_upgrade = getattr(module, "upgrade", None)
        if original_upgrade is None or getattr(original_upgrade, "_codegraph_wrapped", False):
            return

        import sqlalchemy as sa  # noqa: WPS433
        from alembic import op  # noqa: WPS433

        def _safe_upgrade() -> None:
            conn = op.get_bind()
            enum_exists = conn.execute(
                sa.text(
                    "SELECT 1 FROM pg_type WHERE typname = 'pipelinerunstatus'"
                )
            ).scalar()
            if not enum_exists:
                logger.info(
                    "[PATCH/DB] Skipping 1d0bb7fede17: enum 'pipelinerunstatus' does not exist yet (fresh DB)."
                )
                return
            original_upgrade()

        _safe_upgrade._codegraph_wrapped = True  # type: ignore[attr-defined]
        module.upgrade = _safe_upgrade

    _patched_load._codegraph_freshdb_patched = True  # type: ignore[attr-defined]
    _pyfiles.load_python_file = _patched_load
    _alembic_util.load_python_file = _patched_load
    logger.info("[PATCH/DB] Applied Alembic fresh-DB migration guards.")


def _patch_cognee_run_migrations_inprocess() -> None:
    """Replace Cognee subprocess migrations with in-process Alembic run.

    Cognee defaults to ``python -m alembic upgrade head`` in a subprocess,
    which bypasses our loader guards above. Running in-process keeps the
    guards active and allows fresh-DB bootstrap before upgrade.
    """
    try:
        import cognee.run_migrations as _cog_mig  # type: ignore[import-not-found]
    except Exception as exc:  # noqa: BLE001
        logger.warning("[PATCH/DB] Could not import cognee.run_migrations: %s", exc)
        return

    if getattr(_cog_mig.run_migrations, "_inprocess_patched", False):
        return

    async def _inprocess_run_migrations() -> None:
        import asyncio as _asyncio
        import importlib.resources as pkg_resources
        import os
        from pathlib import Path

        from alembic import command
        from alembic.config import Config

        from cognee.infrastructure.databases.relational import get_relational_engine

        # Ensure base ORM tables exist on fresh DBs before data-migrations.
        db_engine = get_relational_engine()
        await db_engine.create_database()

        package_root = str(pkg_resources.files("cognee"))
        alembic_ini_path = os.path.join(package_root, "alembic.ini")
        script_location_path = os.path.join(package_root, "alembic")

        def _do_upgrade() -> None:
            cfg = Config(alembic_ini_path)
            cfg.set_main_option("script_location", script_location_path)
            previous_cwd = Path.cwd()
            try:
                os.chdir(package_root)
                command.upgrade(cfg, "head")
            finally:
                os.chdir(previous_cwd)

        await _asyncio.to_thread(_do_upgrade)

    _inprocess_run_migrations._inprocess_patched = True  # type: ignore[attr-defined]
    _cog_mig.run_migrations = _inprocess_run_migrations
    logger.info("[PATCH/DB] Replaced cognee.run_migrations with in-process runner.")


def _load_upstream_cognee_env() -> None:
    """Load the upstream cognee ``.env`` into this process's environment.

    Why this is necessary
    ---------------------
    Cognee-CodeGraph imports the cognee SDK in-process (see
    ``ingest_pipeline._write_to_cognee`` and ``_run_cognify_layer``).
    Cognee resolves its backend configuration lazily, via
    ``RelationalConfig`` / ``VectorConfig`` / ``GraphConfig`` —
    pydantic-settings classes with ``env_file=".env"`` (relative to
    CWD) and **no env prefix**. That means cognee reads bare
    variables like ``DB_PROVIDER``, ``DATA_ROOT_DIRECTORY``, etc.

    Cognee-CodeGraph's OWN ``.env`` (``Cognee-CodeGraph/.env``) uses
    the prefix ``COGNEE_CODEGRAPH_*`` (see ``app/config.py``), and
    deliberately does NOT contain the cognee backend variables. So
    if we don't seed ``os.environ`` ourselves, cognee inside this
    process falls back to its defaults:

      * ``DB_PROVIDER=sqlite``     → spins up a LOCAL SQLite file
      * ``DATA_ROOT_DIRECTORY``    → ``./.data_storage`` (CWD-relative)
      * ``SYSTEM_ROOT_DIRECTORY``  → ``./.cognee_system`` (CWD-relative)
      * ``CACHE_ROOT_DIRECTORY``   → ``./.cognee_cache``  (CWD-relative)

    Two concrete failure modes that produces:

      1. CodeGraph's SQLite hits ``OperationalError: database is locked``
         under the parallel writers that ``cognee.add`` /
         ``cognee.cognify`` fan out (the same class of bug we
         already fixed for the upstream server by switching to
         Postgres). The user sees 30-minute hangs that eventually
         error out.
      2. CodeGraph writes its LanceDB + Kuzu/Ladybug data into a
         DIFFERENT directory tree than the upstream server, so
         ingests done via CodeGraph are INVISIBLE to the upstream
         server's ``/search`` / ``/datasets`` routes (and vice
         versa). The "shared backend" architecture silently breaks
         in two.

    Loading the upstream ``.env`` into our process unifies CodeGraph
    and the upstream onto the same Postgres + same storage roots,
    so the two processes share state correctly and CodeGraph stops
    creating its own orphan SQLite file.

    Configuration
    -------------
    Path comes from ``COGNEE_UPSTREAM_ENV_PATH`` (default
    ``C:\\Projects\\Reinv.AI\\cognee\\.env``). ``override=False`` so
    explicit OS env vars (CI / containers) still win over the file —
    same precedence the upstream launcher uses.
    """
    import os  # noqa: WPS433 — keep this self-contained for safety
    from pathlib import Path

    default_path = Path(r"C:\Projects\Reinv.AI\cognee\.env")
    env_path = Path(
        os.environ.get("COGNEE_UPSTREAM_ENV_PATH", str(default_path))
    )

    if os.environ.get("DB_PROVIDER"):
        logger.info(
            "[PATCH/ENV] DB_PROVIDER already present in environment; "
            "loading upstream env only for supplemental vars (secrets, "
            "provider keys) with override=False."
        )

    if not env_path.is_file():
        logger.warning(
            "[PATCH/ENV] upstream cognee .env not found at %s; "
            "cognee inside this process will fall back to its "
            "defaults (DB_PROVIDER=sqlite, ./.data_storage, "
            "./.cognee_system, ./.cognee_cache) which will (a) hit "
            "lock contention under parallel writes and (b) be "
            "invisible to the upstream cognee server. Set "
            "COGNEE_UPSTREAM_ENV_PATH or copy the upstream .env "
            "into place.",
            env_path,
        )
        return

    try:
        from dotenv import dotenv_values, load_dotenv  # type: ignore[import-not-found]
    except ImportError:
        logger.warning(
            "[PATCH/ENV] python-dotenv not available; cannot load "
            "upstream env from %s — falling back to whatever is "
            "already in os.environ.",
            env_path,
        )
        return

    load_dotenv(dotenv_path=env_path, override=False)

    # For Dockerized CodeGraph, always prefer upstream LLM/embedding settings
    # from the shared cognee env so this process uses the same provider route
    # and token as the known-good upstream runtime.
    upstream_values = dotenv_values(dotenv_path=env_path)
    force_from_upstream = (
        "LITELLM_API_KEY",
        "OPENAI_API_KEY",
        "LLM_PROVIDER",
        "LLM_ENDPOINT",
        "LLM_API_KEY",
        "LLM_MODEL",
        "EMBEDDING_PROVIDER",
        "EMBEDDING_ENDPOINT",
        "EMBEDDING_API_KEY",
        "EMBEDDING_MODEL",
        "EMBEDDING_DIMENSIONS",
    )
    applied = 0
    for key in force_from_upstream:
        value = upstream_values.get(key)
        if value is None:
            continue
        normalized = str(value).strip()
        if not normalized:
            continue
        os.environ[key] = normalized
        applied += 1
    if applied:
        logger.info(
            "[PATCH/ENV] applied %d upstream LLM/embedding env var(s) from %s",
            applied,
            env_path,
        )

    db_provider = os.environ.get("DB_PROVIDER", "<unset>")
    db_host = os.environ.get("DB_HOST", "<unset>")
    db_name = os.environ.get("DB_NAME", "<unset>")
    system_root = os.environ.get("SYSTEM_ROOT_DIRECTORY", "<unset>")
    logger.info(
        "[PATCH/ENV] loaded upstream cognee env from %s "
        "(DB_PROVIDER=%s DB_HOST=%s DB_NAME=%s SYSTEM_ROOT_DIRECTORY=%s)",
        env_path,
        db_provider,
        db_host,
        db_name,
        system_root,
    )
    if db_provider == "sqlite":
        logger.warning(
            "[PATCH/ENV] upstream .env still has DB_PROVIDER=sqlite; "
            "CodeGraph will hit the same SQLite lock-contention bugs "
            "the upstream just got fixed for. Switch the upstream "
            ".env to DB_PROVIDER=postgres (and run the bootstrap "
            "script) before re-running ingests."
        )


def _normalize_llm_env_secrets() -> None:
    """Normalize LLM key vars across dotenv/docker quoting variants."""
    import os  # noqa: WPS433

    key_vars = (
        "LITELLM_API_KEY",
        "LLM_API_KEY",
        "EMBEDDING_API_KEY",
        "OPENAI_API_KEY",
    )

    for name in key_vars:
        raw = os.environ.get(name)
        if raw is None:
            continue

        value = raw.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'\"', "'"}:
            value = value[1:-1]
        if len(value) >= 2 and value[0] == "<" and value[-1] == ">":
            value = value[1:-1]
        if "$$" in value:
            value = value.replace("$$", "$")

        if value != raw:
            os.environ[name] = value
            logger.info("[PATCH/ENV] normalized env var %s", name)


def _align_llm_embedding_env() -> None:
    """Ensure embedding route vars inherit the configured LLM route vars."""
    import os  # noqa: WPS433

    litellm_key = os.environ.get("LITELLM_API_KEY")
    llm_key = os.environ.get("LLM_API_KEY") or litellm_key
    embedding_key = os.environ.get("EMBEDDING_API_KEY")

    if llm_key and not os.environ.get("LLM_API_KEY"):
        os.environ["LLM_API_KEY"] = llm_key
        logger.info("[PATCH/ENV] derived LLM_API_KEY from LITELLM_API_KEY")

    if llm_key and not embedding_key:
        os.environ["EMBEDDING_API_KEY"] = llm_key
        logger.info("[PATCH/ENV] derived EMBEDDING_API_KEY from LLM_API_KEY")

    llm_endpoint = os.environ.get("LLM_ENDPOINT")
    if llm_endpoint and not os.environ.get("EMBEDDING_ENDPOINT"):
        os.environ["EMBEDDING_ENDPOINT"] = llm_endpoint
        logger.info("[PATCH/ENV] derived EMBEDDING_ENDPOINT from LLM_ENDPOINT")


def _apply_litellm_dimensions_patch() -> None:
    """Strip ``dimensions=`` from litellm embedding calls.

    See ``Cognee-Migration/app/_cognee_patches.py`` for the full
    rationale — this is a byte-for-byte port of that fix into a
    sibling process so we don't depend on Cognee-Migration being
    importable.
    """
    try:
        import litellm  # type: ignore
    except ImportError:
        logger.error(
            "[PATCH/LITELLM] litellm is not importable — is the "
            "cognee venv active? Run "
            "C:\\Projects\\Reinv.AI\\cognee\\.venv\\Scripts\\Activate.ps1 "
            "first."
        )
        return

    if not getattr(litellm.aembedding, "_dim_strip_patched", False):
        _original_aembedding = litellm.aembedding

        async def _patched_aembedding(*args: Any, **kwargs: Any) -> Any:
            kwargs.pop("dimensions", None)

            model_name = str(kwargs.get("model") or "")

            # Route bare Cohere IDs through the OpenAI-compatible alias used
            # by the LiteLLM proxy, then normalize Bedrock-required list params.
            if model_name == "cohere.embed-multilingual-v3":
                kwargs["model"] = "openai/cohere.embed-multilingual-v3"
                model_name = kwargs["model"]

            if model_name == "openai/cohere.embed-multilingual-v3":
                encoding_format = kwargs.get("encoding_format")
                if isinstance(encoding_format, str):
                    normalized = encoding_format.strip()
                    kwargs["encoding_format"] = [normalized] if normalized else ["float"]
                elif encoding_format is None:
                    kwargs["encoding_format"] = ["float"]

            embedding_types = kwargs.get("embedding_types")
            if isinstance(embedding_types, str):
                normalized = embedding_types.strip()
                if normalized:
                    kwargs["embedding_types"] = [normalized]
                else:
                    kwargs.pop("embedding_types", None)

            return await _original_aembedding(*args, **kwargs)

        _patched_aembedding._dim_strip_patched = True  # type: ignore[attr-defined]
        _patched_aembedding.__wrapped__ = _original_aembedding  # type: ignore[attr-defined]
        litellm.aembedding = _patched_aembedding
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.aembedding to strip the "
            "unsupported 'dimensions' kwarg before each call."
        )

    if hasattr(litellm, "embedding") and not getattr(
        litellm.embedding, "_dim_strip_patched", False
    ):
        _original_embedding = litellm.embedding

        def _patched_embedding(*args: Any, **kwargs: Any) -> Any:
            kwargs.pop("dimensions", None)
            return _original_embedding(*args, **kwargs)

        _patched_embedding._dim_strip_patched = True  # type: ignore[attr-defined]
        _patched_embedding.__wrapped__ = _original_embedding  # type: ignore[attr-defined]
        litellm.embedding = _patched_embedding
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.embedding (sync) to "
            "strip the unsupported 'dimensions' kwarg before each call."
        )


def _apply_litellm_truncate_patch() -> None:
    """Truncate every input string before calling the embedding endpoint.

    Bedrock's Cohere embed front-end enforces ``maxLength: 2048``
    chars per item in ``texts``. Any longer input is rejected with
    ``Malformed input request`` and no auto-truncation. We clip on
    our side using a configurable budget (``settings.embed_max_chars``,
    default 2000 — slightly under the wall to leave headroom for
    multi-byte UTF-8 and provider-side token mapping).

    Cognee can pass the input as a positional arg, as ``input=``, or
    (legacy) ``texts=``. We normalise all three so the truncation
    sits in one place. Strings ARE silently mutated; lists are
    rebuilt to a list of clipped strings (numerical inputs are left
    untouched).
    """
    try:
        import litellm  # type: ignore
    except ImportError:
        logger.error(
            "[PATCH/LITELLM] litellm is not importable for truncate "
            "patch."
        )
        return

    try:
        from app.config import settings
        max_chars = int(getattr(settings, "embed_max_chars", 2000) or 2000)
    except Exception:  # noqa: BLE001
        # Config import shouldn't fail here, but if it does fall
        # back to the conservative Bedrock-Cohere ceiling.
        max_chars = 2000

    def _clip(value: Any) -> tuple[Any, int]:
        """Return ``(clipped_value, truncated_count)``.

        ``truncated_count`` is the number of strings we actually
        shortened — used purely for the log line below.
        """
        if isinstance(value, str):
            if len(value) > max_chars:
                return value[:max_chars], 1
            return value, 0
        if isinstance(value, list):
            count = 0
            out: list[Any] = []
            for item in value:
                if isinstance(item, str) and len(item) > max_chars:
                    out.append(item[:max_chars])
                    count += 1
                else:
                    out.append(item)
            return out, count
        return value, 0

    def _apply_to_kwargs(args: tuple, kwargs: dict) -> tuple[tuple, dict, int]:
        """Clip whichever of args[0] / kwargs[input|texts] holds the
        embedding input. Returns the rewritten ``(args, kwargs, n)``."""
        total = 0

        for key in ("input", "texts"):
            if key in kwargs:
                kwargs[key], n = _clip(kwargs[key])
                total += n

        if args and total == 0:
            # Some callers pass the input positionally — first arg
            # is the only candidate per litellm's signature.
            first, n = _clip(args[0])
            args = (first,) + tuple(args[1:])
            total += n

        return args, kwargs, total

    if not getattr(litellm.aembedding, "_truncate_patched", False):
        _aembedding = litellm.aembedding

        async def _truncating_aembedding(*args: Any, **kwargs: Any) -> Any:
            args, kwargs, n = _apply_to_kwargs(args, kwargs)
            if n:
                logger.info(
                    "[PATCH/LITELLM] truncated %d embedding input(s) "
                    "to %d chars to fit Bedrock/Cohere's window.",
                    n,
                    max_chars,
                )
            return await _aembedding(*args, **kwargs)

        _truncating_aembedding._truncate_patched = True  # type: ignore[attr-defined]
        _truncating_aembedding.__wrapped__ = _aembedding  # type: ignore[attr-defined]
        litellm.aembedding = _truncating_aembedding
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.aembedding to clip each "
            "input string to <=%d chars before forwarding to the "
            "provider.",
            max_chars,
        )

    if hasattr(litellm, "embedding") and not getattr(
        litellm.embedding, "_truncate_patched", False
    ):
        _embedding = litellm.embedding

        def _truncating_embedding(*args: Any, **kwargs: Any) -> Any:
            args, kwargs, n = _apply_to_kwargs(args, kwargs)
            if n:
                logger.info(
                    "[PATCH/LITELLM] truncated %d embedding input(s) "
                    "to %d chars (sync) to fit Bedrock/Cohere's "
                    "window.",
                    n,
                    max_chars,
                )
            return _embedding(*args, **kwargs)

        _truncating_embedding._truncate_patched = True  # type: ignore[attr-defined]
        _truncating_embedding.__wrapped__ = _embedding  # type: ignore[attr-defined]
        litellm.embedding = _truncating_embedding
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.embedding (sync) to clip "
            "each input string to <=%d chars before forwarding to the "
            "provider.",
            max_chars,
        )


def _apply_litellm_bedrock_cohere_embedding_types_patch() -> None:
    """Ensure Bedrock Cohere ``embedding_types`` is always array-shaped."""
    try:
        from litellm.llms.bedrock.embed.cohere_transformation import (  # type: ignore
            BedrockCohereEmbeddingConfig,
        )
    except ImportError:
        logger.info(
            "[PATCH/LITELLM] Bedrock Cohere transformer not importable; "
            "skipping embedding_types normalization patch."
        )
        return

    _original = BedrockCohereEmbeddingConfig.map_openai_params
    if getattr(_original, "_embedding_types_list_patched", False):
        return

    def _patched_map_openai_params(
        self: Any,
        non_default_params: dict,
        optional_params: dict,
    ) -> dict:
        mapped = _original(self, non_default_params, optional_params)
        embedding_types = mapped.get("embedding_types")
        if isinstance(embedding_types, str):
            normalized = embedding_types.strip()
            if normalized:
                mapped["embedding_types"] = [normalized]
            else:
                mapped.pop("embedding_types", None)
        return mapped

    _patched_map_openai_params._embedding_types_list_patched = True  # type: ignore[attr-defined]
    _patched_map_openai_params.__wrapped__ = _original  # type: ignore[attr-defined]
    BedrockCohereEmbeddingConfig.map_openai_params = _patched_map_openai_params
    logger.info(
        "[PATCH/LITELLM] wrapped Bedrock Cohere map_openai_params to "
        "coerce embedding_types to list form."
    )


def _apply_tiktoken_model_fallback_patch() -> None:
    """Register tokenizer fallbacks for Cohere embed model aliases."""
    try:
        import tiktoken.model as tmodel  # type: ignore
    except ImportError:
        logger.info(
            "[PATCH/TIKTOKEN] tiktoken not importable; skipping model-map fallback patch."
        )
        return

    marker = "_codegraph_cohere_modelmap_patched"
    if getattr(tmodel, marker, False):
        return

    fallback_encoding = "cl100k_base"
    for model_name in (
        "cohere.embed-multilingual-v3",
        "openai/cohere.embed-multilingual-v3",
    ):
        if model_name not in tmodel.MODEL_TO_ENCODING:
            tmodel.MODEL_TO_ENCODING[model_name] = fallback_encoding

    setattr(tmodel, marker, True)
    logger.info(
        "[PATCH/TIKTOKEN] registered tokenizer fallback '%s' for Cohere "
        "embed model aliases.",
        fallback_encoding,
    )


# Non-whitespace stand-in for chunk text that normalises to empty. Must
# contain at least one non-whitespace character to satisfy Bedrock's
# Claude validator.
_EMPTY_MESSAGE_PLACEHOLDER = "(empty)"


def _scrub_empty_message_content(messages: Any) -> int:
    """Replace whitespace-only message content in-place; return #fixed.

    Handles both ``content: str`` and the Anthropic multi-block
    ``content: [{"type": "text", "text": ...}]`` shapes.
    """
    if not isinstance(messages, list):
        return 0
    fixed = 0
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if isinstance(content, str):
            if content.strip() == "":
                msg["content"] = _EMPTY_MESSAGE_PLACEHOLDER
                fixed += 1
        elif isinstance(content, list):
            for block in content:
                if (
                    isinstance(block, dict)
                    and block.get("type") == "text"
                    and isinstance(block.get("text"), str)
                    and block["text"].strip() == ""
                ):
                    block["text"] = _EMPTY_MESSAGE_PLACEHOLDER
                    fixed += 1
    return fixed


def _apply_litellm_empty_message_patch() -> None:
    """Sanitise whitespace-only message content before completion calls.

    Why this is necessary here (and not only upstream)
    --------------------------------------------------
    Cognee-CodeGraph runs ``cognee.cognify`` IN-PROCESS (see
    ``ingest_pipeline._run_cognify_layer``), so the per-chunk extraction
    completion calls execute against THIS process's ``litellm`` — the
    upstream launcher's identical patch never touches them. A repo whose
    files include comment-only / whitespace-only sources produces chunks
    that normalise to empty text, and Bedrock's Claude validator rejects
    the resulting message::

        litellm.BadRequestError: BedrockException - {"message":"... messages:
        text content blocks must contain non-whitespace text"}

    instructor then retries the SAME empty input (identical failures)
    until the cognify job aborts. We swap blank content for a single
    non-whitespace placeholder so the request is valid; the model
    returns a trivial result for that chunk and the pipeline continues.
    Idempotent via a marker attribute.
    """
    try:
        import litellm  # type: ignore
    except ImportError:
        logger.error(
            "[PATCH/LITELLM] litellm is not importable for empty-message "
            "patch."
        )
        return

    if not getattr(litellm.acompletion, "_empty_msg_patched", False):
        _acompletion = litellm.acompletion

        async def _patched_acompletion(*args: Any, **kwargs: Any) -> Any:
            fixed = _scrub_empty_message_content(kwargs.get("messages"))
            if fixed:
                logger.info(
                    "[PATCH/LITELLM] empty-message patch: replaced %d blank "
                    "message content block(s) with %r before acompletion.",
                    fixed,
                    _EMPTY_MESSAGE_PLACEHOLDER,
                )
            return await _acompletion(*args, **kwargs)

        _patched_acompletion._empty_msg_patched = True  # type: ignore[attr-defined]
        _patched_acompletion.__wrapped__ = _acompletion  # type: ignore[attr-defined]
        litellm.acompletion = _patched_acompletion
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.acompletion to replace blank "
            "message content before each call (avoids Bedrock/Claude "
            "'non-whitespace text' rejection)."
        )

    if hasattr(litellm, "completion") and not getattr(
        litellm.completion, "_empty_msg_patched", False
    ):
        _completion = litellm.completion

        def _patched_completion(*args: Any, **kwargs: Any) -> Any:
            fixed = _scrub_empty_message_content(kwargs.get("messages"))
            if fixed:
                logger.info(
                    "[PATCH/LITELLM] empty-message patch: replaced %d blank "
                    "message content block(s) with %r before completion (sync).",
                    fixed,
                    _EMPTY_MESSAGE_PLACEHOLDER,
                )
            return _completion(*args, **kwargs)

        _patched_completion._empty_msg_patched = True  # type: ignore[attr-defined]
        _patched_completion.__wrapped__ = _completion  # type: ignore[attr-defined]
        litellm.completion = _patched_completion
        logger.info(
            "[PATCH/LITELLM] wrapped litellm.completion (sync) to replace "
            "blank message content before each call."
        )
