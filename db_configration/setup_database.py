#!/usr/bin/env python3
"""
Database Setup Script for Integration Hub

This script creates the required database and tables for the Integration Hub.
It reads connection details from DATABASE_URL environment variable or .env file.

Prerequisites:
    - PostgreSQL server running (local or remote)
    - Python 3.9+ with psycopg2-binary installed

Usage:
    python src/helpers/setup_database.py [--keep-existing]

Options:
    --keep-existing    Keep existing tables (default: drops and recreates)

Environment Variables (or set in .env file):
    DATABASE_URL     PostgreSQL connection URL (e.g., postgresql://user:pass@host:port/dbname)
"""

import os
import sys
import argparse
import json
import uuid
from pathlib import Path


def load_env_file():
    """Load environment variables from .env file if it exists."""
    # .env is at project root (2 levels up: db_configration/ -> integration-hub/)
    env_path = Path(__file__).parent.parent / ".env"
    print(f"🔍 Looking for .env at: {env_path}")
    if env_path.exists():
        print(f"✅ Found .env file, loading...")
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key not in os.environ:  # Don't override existing env vars
                        os.environ[key] = value
                        print(f"  📝 Loaded {key}")
    else:
        print(f"⚠️  .env file not found at {env_path}")


def get_db_config():
    """Get database configuration from DATABASE_URL environment variable."""
    from urllib.parse import urlparse

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL environment variable not set")
        sys.exit(1)

    print(f"📋 Using DATABASE_URL: {database_url}")

    # Parse the DATABASE_URL
    parsed = urlparse(database_url)

    return {
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
        "database": parsed.path.lstrip("/") if parsed.path else "integration_hub_rak",
        "user": parsed.username or "postgres",
        "password": parsed.password or "",
    }


def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import psycopg2

        print("✅ psycopg2 is installed")
        return True
    except ImportError:
        print(
            "❌ psycopg2 is not installed. Install it with: pip install psycopg2-binary"
        )
        return False


def test_connection(config, use_admin_database=False):
    """Test connection to PostgreSQL server/database."""
    import psycopg2

    test_config = config.copy()
    if use_admin_database:
        test_config["database"] = "postgres"

    try:
        target = test_config.get("database")
        conn = psycopg2.connect(**test_config)
        conn.close()
        print("✅ PostgreSQL connection successful")
        return True
    except psycopg2.OperationalError as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False


def create_database_if_not_exists(config):
    """Create the database if it doesn't exist."""
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    db_name = config["database"]
    admin_config = config.copy()
    admin_config["database"] = "postgres"

    try:
        conn = psycopg2.connect(**admin_config)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (db_name,)
        )
        exists = cursor.fetchone()

        if not exists:
            cursor.execute(f'CREATE DATABASE "{db_name}"')

        cursor.close()
        conn.close()
        return True
    except psycopg2.Error:
        return False


def run_schema(config, drop_existing=False):
    """Execute the schema.sql file to create tables."""
    import psycopg2

    # schema.sql is in db_configration/ directory (same level as this script)
    schema_path = Path(__file__).parent / "schema.sql"

    print(f"📍 Looking for schema at: {schema_path}")

    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        return False

    try:
        print("🔗 Connecting to database...")
        conn = psycopg2.connect(**config)
        cursor = conn.cursor()

        if drop_existing:
            print("🗑️  Dropping existing tables...")
            cursor.execute("""
                DROP TABLE IF EXISTS agent_registry CASCADE;
                DROP TABLE IF EXISTS ih_tenant_configs CASCADE;
            """)
            conn.commit()

        # Read and execute schema (WITHOUT sample data - only table definitions)
        print("📄 Reading schema file...")
        with open(schema_path) as f:
            schema_sql = f.read()

        print("🔨 Creating tables...")
        cursor.execute(schema_sql)
        conn.commit()

        # Verify tables were created
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        tables = [row[0] for row in cursor.fetchall()]
        print(f"✅ Created tables: {', '.join(tables)}")

        cursor.close()
        conn.close()
        return True

    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def load_sample_data(config, load_samples=True):
    """Load sample data from config files."""
    if not load_samples:
        print("⏭️  Skipping sample data loading (--no-samples flag set)")
        return True

    import psycopg2
    import psycopg2.extras

    # Config files are in config/ directory (2 levels up: db_configration/ -> integration-hub/ -> config/)
    config_dir = Path(__file__).parent.parent / "config"
    tenant_config_file = config_dir / "sample_tenant_configs.json"
    agents_config_file = config_dir / "sample_agents.json"
    context_builder_config_file = config_dir / "context_builder_config.json"

    print(f"📂 Looking for config files in: {config_dir}")

    try:
        conn = psycopg2.connect(**config)
        cursor = conn.cursor()
        tenant_configs = []
        agents = []

        def _json_dumps(value):
            if value is None:
                return None
            return json.dumps(value, sort_keys=True)

        cursor.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'ih_tenant_configs'
            """
        )
        tenant_columns = {row[0] for row in cursor.fetchall()}

        cursor.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'agent_registry'
            """
        )
        agent_columns = {row[0] for row in cursor.fetchall()}

        # Load tenant configs
        if tenant_config_file.exists():
            print(f"📋 Loading tenant configurations from {tenant_config_file.name}...")
            with open(tenant_config_file) as f:
                tenant_configs = json.load(f)

            for tenant in tenant_configs:
                tenant_data = {
                    "tenant_id": tenant.get("tenant_id"),
                    "tenant_name": tenant.get("tenant_name"),
                    "litellm_proxy_url": tenant.get("litellm_proxy_url"),
                    "litellm_api_key": tenant.get("litellm_api_key"),
                    "mcp_server_urls": _json_dumps(tenant.get("mcp_server_urls", [])),
                    "enable_fallback_agent": tenant.get("enable_fallback_agent", True),
                    "fallback_agent_id": tenant.get("fallback_agent_id"),
                    "enable_secondary_agents": tenant.get("enable_secondary_agents", True),
                    "max_secondary_agents": tenant.get("max_secondary_agents", 3),
                    "agentic_mode_enabled": tenant.get("agentic_mode_enabled", True),
                    "max_agentic_iterations": tenant.get("max_agentic_iterations", 10),
                    "tools_requiring_approval": _json_dumps(
                        tenant.get(
                            "tools_requiring_approval",
                            ["journey.run", "journey.delete", "email.send"],
                        )
                    ),
                    "allowed_models": _json_dumps(tenant.get("allowed_models")),
                    "mcp_allowed_tools": _json_dumps(tenant.get("mcp_allowed_tools")),
                }

                tenant_insert_cols = [
                    "tenant_id",
                    "tenant_name",
                    "litellm_proxy_url",
                    "litellm_api_key",
                    "mcp_server_urls",
                    "enable_fallback_agent",
                    "fallback_agent_id",
                    "enable_secondary_agents",
                    "max_secondary_agents",
                    "allowed_models",
                ]
                if "agentic_mode_enabled" in tenant_columns:
                    tenant_insert_cols.append("agentic_mode_enabled")
                if "max_agentic_iterations" in tenant_columns:
                    tenant_insert_cols.append("max_agentic_iterations")
                if "tools_requiring_approval" in tenant_columns:
                    tenant_insert_cols.append("tools_requiring_approval")
                if "mcp_allowed_tools" in tenant_columns:
                    tenant_insert_cols.append("mcp_allowed_tools")

                tenant_updatable_cols = [
                    col for col in tenant_insert_cols if col != "tenant_id"
                ]

                tenant_sql = f"""
                    INSERT INTO ih_tenant_configs ({', '.join(tenant_insert_cols)})
                    VALUES ({', '.join([f'%({c})s' for c in tenant_insert_cols])})
                    ON CONFLICT (tenant_id) DO UPDATE SET
                        {', '.join([f'{c} = EXCLUDED.{c}' for c in tenant_updatable_cols])}
                    WHERE
                        {' OR '.join([f'ih_tenant_configs.{c} IS DISTINCT FROM EXCLUDED.{c}' for c in tenant_updatable_cols])}
                """

                cursor.execute(
                    """
                    INSERT INTO ih_tenant_configs 
                    (tenant_id, tenant_name, litellm_proxy_url, litellm_api_key, llm_cache_config, mcp_server_urls, enable_fallback_agent, fallback_agent_id, enable_secondary_agents, max_secondary_agents, allowed_models)
                    VALUES (%(tenant_id)s, %(tenant_name)s, %(litellm_proxy_url)s, %(litellm_api_key)s, %(llm_cache_config)s, %(mcp_server_urls)s, %(enable_fallback_agent)s, %(fallback_agent_id)s, %(enable_secondary_agents)s, %(max_secondary_agents)s, %(allowed_models)s)
                    ON CONFLICT (tenant_id) DO UPDATE SET
                        tenant_name = EXCLUDED.tenant_name,
                        litellm_proxy_url = EXCLUDED.litellm_proxy_url,
                        litellm_api_key = EXCLUDED.litellm_api_key,
                        llm_cache_config = EXCLUDED.llm_cache_config,
                        mcp_server_urls = EXCLUDED.mcp_server_urls,
                        enable_fallback_agent = EXCLUDED.enable_fallback_agent,
                        fallback_agent_id = EXCLUDED.fallback_agent_id,
                        enable_secondary_agents = EXCLUDED.enable_secondary_agents,
                        max_secondary_agents = EXCLUDED.max_secondary_agents,
                        allowed_models = EXCLUDED.allowed_models
                """,
                    {
                        **tenant,
                        "llm_cache_config": psycopg2.extras.Json(tenant.get("llm_cache_config"))
                        if tenant.get("llm_cache_config") is not None
                        else None,
                        "mcp_server_urls": json.dumps(tenant["mcp_server_urls"]),
                        "enable_secondary_agents": tenant.get(
                            "enable_secondary_agents", True
                        ),
                        "max_secondary_agents": tenant.get("max_secondary_agents", 3),
                        "allowed_models": (
                            json.dumps(tenant["allowed_models"])
                            if tenant.get("allowed_models") is not None
                            else None
                        ),
                    },
                    tenant_sql,
                    tenant_data,
                )
            conn.commit()
            print(f"✅ Loaded {len(tenant_configs)} tenant configuration(s)")
        else:
            print(f"⚠️  Tenant config file not found: {tenant_config_file}")

        # Load agent registry
        if agents_config_file.exists():
            print(f"🤖 Loading agents from {agents_config_file.name}...")
            with open(agents_config_file) as f:
                agents = json.load(f)

            for agent in agents:
                # Prepare agent data
                agent_data = {
                    "agent_id": agent.get("agent_id"),
                    "tenant_id": agent.get("tenant_id"),
                    "agent_name": agent.get("agent_name"),
                    "display_name": agent.get("display_name"),
                    "agent_type": agent.get("agent_type"),
                    "provider": agent.get("provider"),
                    "url": agent.get("url"),
                    "protocol_version": agent.get("protocol_version"),
                    "agent_card": _json_dumps(agent.get("agent_card")),
                    "runtime": _json_dumps(agent.get("runtime")),
                    "skills": _json_dumps(agent.get("skills")),
                    "supported_input_modes": agent.get("supported_input_modes"),
                    "supported_output_modes": agent.get("supported_output_modes"),
                    "description": agent.get("description"),
                    "version": agent.get("version", "1.0.0"),
                    "tags": agent.get("tags"),
                    "dependencies": agent.get("dependencies"),
                    "agent_metadata": _json_dumps(agent.get("metadata", {})),
                    "marketplace_info": _json_dumps(agent.get("marketplace_info")),
                    "status": agent.get("status", "active"),
                    "registered_at": agent.get("registered_at"),
                    "last_executed_at": agent.get("last_executed_at"),
                    "is_active": agent.get("is_active", True),
                    "enabled": agent.get("enabled", True),
                }

                agent_insert_cols = [
                    "agent_id",
                    "tenant_id",
                    "agent_name",
                    "display_name",
                    "agent_type",
                    "provider",
                    "url",
                    "protocol_version",
                    "agent_card",
                    "runtime",
                    "skills",
                    "supported_input_modes",
                    "supported_output_modes",
                    "description",
                    "version",
                    "tags",
                    "dependencies",
                    "agent_metadata",
                    "status",
                    "registered_at",
                    "is_active",
                ]
                if "marketplace_info" in agent_columns:
                    agent_insert_cols.append("marketplace_info")
                if "last_executed_at" in agent_columns:
                    agent_insert_cols.append("last_executed_at")
                if "enabled" in agent_columns:
                    agent_insert_cols.append("enabled")

                jsonb_cols = {"agent_card", "runtime", "skills", "agent_metadata", "marketplace_info"}
                agent_values = []
                for col in agent_insert_cols:
                    if col in jsonb_cols:
                        agent_values.append(f"CAST(%({col})s AS jsonb)")
                    else:
                        agent_values.append(f"%({col})s")

                agent_updatable_cols = [col for col in agent_insert_cols if col != "agent_id"]
                agent_sql = f"""
                    INSERT INTO agent_registry ({', '.join(agent_insert_cols)})
                    VALUES ({', '.join(agent_values)})
                    ON CONFLICT (agent_id) DO UPDATE SET
                        {', '.join([f'{c} = EXCLUDED.{c}' for c in agent_updatable_cols])}
                    WHERE
                        {' OR '.join([f'agent_registry.{c} IS DISTINCT FROM EXCLUDED.{c}' for c in agent_updatable_cols])}
                """

                # Convert Python lists/dicts to PostgreSQL compatible formats
                cursor.execute(
                    agent_sql,
                    agent_data,
                )
            conn.commit()
            print(f"✅ Loaded {len(agents)} agent(s)")
        else:
            print(f"⚠️  Agent config file not found: {agents_config_file}")

        # Load Context Builder configuration (settings + sources)
        if context_builder_config_file.exists():
            print(
                f"🧭 Loading context builder config from {context_builder_config_file.name}..."
            )
            with open(context_builder_config_file) as f:
                cb_config = json.load(f)

            cb_tenant_id = os.getenv("CONTEXT_BUILDER_TENANT_ID", "ihtenant1")

            cursor.execute(
                """
                INSERT INTO ih_context_builder_configs (
                    tenant_id, enabled, retrieval_strategy, max_context_chars,
                    fallback_to_llm_only, retrieval_triggers, project_context, chat_context
                ) VALUES (
                    %(tenant_id)s, %(enabled)s, %(retrieval_strategy)s, %(max_context_chars)s,
                    %(fallback_to_llm_only)s, CAST(%(retrieval_triggers)s AS jsonb),
                    CAST(%(project_context)s AS jsonb), CAST(%(chat_context)s AS jsonb)
                )
                ON CONFLICT (tenant_id) DO UPDATE SET
                    enabled = EXCLUDED.enabled,
                    retrieval_strategy = EXCLUDED.retrieval_strategy,
                    max_context_chars = EXCLUDED.max_context_chars,
                    fallback_to_llm_only = EXCLUDED.fallback_to_llm_only,
                    retrieval_triggers = EXCLUDED.retrieval_triggers,
                    project_context = EXCLUDED.project_context,
                    chat_context = EXCLUDED.chat_context
                """,
                {
                    "tenant_id": cb_tenant_id,
                    "enabled": cb_config.get("enabled", True),
                    "retrieval_strategy": cb_config.get("retrieval_strategy", "priority"),
                    "max_context_chars": cb_config.get("max_context_chars", 30000),
                    "fallback_to_llm_only": cb_config.get("fallback_to_llm_only", True),
                    "retrieval_triggers": _json_dumps(cb_config.get("retrieval_triggers")),
                    "project_context": _json_dumps(cb_config.get("project_context")),
                    "chat_context": _json_dumps(cb_config.get("chat_context")),
                },
            )

            cb_sources = cb_config.get("context_sources", [])
            for source in cb_sources:
                cursor.execute(
                    """
                    INSERT INTO ih_context_builder_sources (
                        id, tenant_id, name, enabled, priority, ask_mode, event_source,
                        requires_synthesis, applicable_phases, enterprise_memory
                    ) VALUES (
                        %(id)s, %(tenant_id)s, %(name)s, %(enabled)s, %(priority)s,
                        %(ask_mode)s, %(event_source)s, %(requires_synthesis)s,
                        %(applicable_phases)s, CAST(%(enterprise_memory)s AS jsonb)
                    )
                    ON CONFLICT (tenant_id, name) DO UPDATE SET
                        enabled = EXCLUDED.enabled,
                        priority = EXCLUDED.priority,
                        ask_mode = EXCLUDED.ask_mode,
                        event_source = EXCLUDED.event_source,
                        requires_synthesis = EXCLUDED.requires_synthesis,
                        applicable_phases = EXCLUDED.applicable_phases,
                        enterprise_memory = EXCLUDED.enterprise_memory
                    """,
                    {
                        "id": str(uuid.uuid4()),
                        "tenant_id": cb_tenant_id,
                        "name": source.get("name"),
                        "enabled": source.get("enabled", True),
                        "priority": source.get("priority", 1),
                        "ask_mode": source.get("askMode", source.get("ask_mode", False)),
                        "event_source": source.get(
                            "eventSource", source.get("event_source")
                        ),
                        "requires_synthesis": source.get("requires_synthesis", False),
                        "applicable_phases": source.get("applicable_phases"),
                        "enterprise_memory": _json_dumps(
                            source.get("enterprise_memory", {})
                        ),
                    },
                )

            # Prune sources no longer present in the config for this tenant.
            desired_source_names = [
                s.get("name") for s in cb_sources if s.get("name")
            ]
            if desired_source_names:
                cursor.execute(
                    """
                    DELETE FROM ih_context_builder_sources
                    WHERE tenant_id = %s AND NOT (name = ANY(%s::text[]))
                    """,
                    (cb_tenant_id, desired_source_names),
                )
            else:
                cursor.execute(
                    "DELETE FROM ih_context_builder_sources WHERE tenant_id = %s",
                    (cb_tenant_id,),
                )
            conn.commit()
            print(f"✅ Loaded context builder config ({len(cb_sources)} source(s))")
        else:
            print(
                f"⚠️  Context builder config file not found: {context_builder_config_file}"
            )

        # Exact sync: remove rows that are no longer present in config files.
        desired_agent_ids = [a.get("agent_id") for a in agents if a.get("agent_id")]
        desired_tenant_ids = [t.get("tenant_id") for t in tenant_configs if t.get("tenant_id")]

        if agents_config_file.exists():
            if desired_agent_ids:
                cursor.execute(
                    """
                    DELETE FROM agent_registry
                    WHERE NOT (agent_id = ANY(%s::text[]))
                    """,
                    (desired_agent_ids,),
                )
            else:
                cursor.execute("DELETE FROM agent_registry")
            print(f"🧹 Pruned stale agents: {cursor.rowcount}")

        if tenant_config_file.exists():
            if desired_tenant_ids:
                cursor.execute(
                    """
                    DELETE FROM ih_tenant_configs
                    WHERE NOT (tenant_id = ANY(%s::text[]))
                    """,
                    (desired_tenant_ids,),
                )
            else:
                cursor.execute("DELETE FROM ih_tenant_configs")
            print(f"🧹 Pruned stale tenants: {cursor.rowcount}")

        conn.commit()

        cursor.close()
        conn.close()
        return True

    except (psycopg2.Error, json.JSONDecodeError, FileNotFoundError) as e:
        print(f"❌ Error loading sample data: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Set up the Integration Hub database (drops and recreates tables by default)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Basic setup (DROPS and recreates tables with fresh sample data)
    python setup_database.py

    # Keep existing tables (only create if they don't exist)
    python setup_database.py --keep-existing

    # Drop and recreate without loading sample data
    python setup_database.py --no-samples

WARNING: By default, this script DROPS existing tables and recreates them.
         Use --keep-existing to preserve existing data.

Environment Variables:
    DB_HOST          PostgreSQL host (default: localhost)
    DB_PORT          PostgreSQL port (default: 5432)
    DB_NAME          Database name (default: integration_hub)
    DB_USER          Database user (default: postgres)
    DB_PASSWORD      Database password (required)
        """,
    )
    parser.add_argument(
        "--keep-existing",
        action="store_true",
        help="Keep existing tables and data (don't drop). Only create tables if they don't exist.",
    )
    parser.add_argument(
        "--no-samples",
        action="store_true",
        help="Skip loading sample data from config files",
    )
    parser.add_argument(
        "--skip-db-create",
        action="store_true",
        help="Skip admin-database checks and CREATE DATABASE attempt (recommended in managed/prod DBs).",
    )
    args = parser.parse_args()

    # Load .env file
    load_env_file()

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Get configuration
    config = get_db_config()

    # Connect to target DB directly when possible.
    target_db_connected = test_connection(config)

    if not target_db_connected:
        if args.skip_db_create:
            print("❌ Could not connect to target DB and --skip-db-create is set")
            sys.exit(1)

        # Fallback for local/dev environments where DB creation is allowed.
        if not test_connection(config, use_admin_database=True):
            sys.exit(1)

        if not create_database_if_not_exists(config):
            print("❌ Failed to create database (insufficient privilege or connectivity issue)")
            sys.exit(1)

        if not test_connection(config):
            print("❌ Database exists but target DB connection still fails")
            sys.exit(1)

    # Run schema (drop existing by default unless --keep-existing is specified)
    drop_existing = not args.keep_existing
    if not run_schema(config, drop_existing=drop_existing):
        sys.exit(1)

    # Load sample data from config files
    if not load_sample_data(config, load_samples=not args.no_samples):
        sys.exit(1)


if __name__ == "__main__":
    main()
