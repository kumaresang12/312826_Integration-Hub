#!/usr/bin/env python3
"""
Database Setup Script for Integration Hub

This script creates the required database and tables for the Integration Hub.
It reads connection details from DATABASE_URL environment variable or .env file.

Prerequisites:
    - PostgreSQL server running (local or remote)
    - Python 3.9+ with psycopg2-binary installed

Usage:
    python db_configration/setup_database.py [--keep-existing]

Options:
    --keep-existing    Keep existing tables (default: drops and recreates)
    --seed-only        Only seed/update data from config files (no schema changes)

Environment Variables (or set in .env file):
    DATABASE_URL     PostgreSQL connection URL (e.g., postgresql://user:pass@host:port/dbname)
"""

import os
import sys
import argparse
import json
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


def test_connection(config, use_admin_database=True):
    """Test connection to PostgreSQL server.

    Args:
        config: Parsed DB config derived from DATABASE_URL.
        use_admin_database: When True, test against 'postgres' DB for admin ops.
            When False, test against target DB from DATABASE_URL.
    """
    import psycopg2

    test_config = config.copy()
    if use_admin_database:
        # Used for create-db flow where admin access is required.
        test_config["database"] = "postgres"

    try:
        target_db = test_config.get("database")
        print(f"🧪 Testing PostgreSQL connection (database={target_db})...")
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
    except psycopg2.Error as e:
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
    """Load sample data from config files and sync DB to config state."""
    if not load_samples:
        print("⏭️  Skipping sample data loading (--no-samples flag set)")
        return True

    import psycopg2
    import psycopg2.extras

    # Config files are in config/ directory (2 levels up: db_configration/ -> integration-hub/ -> config/)
    config_dir = Path(__file__).parent.parent / "config"
    tenant_config_file = config_dir / "sample_tenant_configs.json"
    agents_config_file = config_dir / "sample_agents.json"

    print(f"📂 Looking for config files in: {config_dir}")

    try:
        conn = psycopg2.connect(**config)
        cursor = conn.cursor()

        # Load tenant configs
        if tenant_config_file.exists():
            print(f"📋 Loading tenant configurations from {tenant_config_file.name}...")
            with open(tenant_config_file) as f:
                tenant_configs = json.load(f)

            cursor.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'ih_tenant_configs'
                  AND column_name = 'mcp_allowed_tools'
                """
            )
            has_mcp_allowed_tools = cursor.fetchone() is not None

            tenant_ids = []
            for tenant in tenant_configs:
                tenant_ids.append(tenant["tenant_id"])
                payload = {
                    **tenant,
                    "mcp_server_urls": json.dumps(tenant.get("mcp_server_urls", [])),
                    "mcp_allowed_tools": (
                        json.dumps(tenant["mcp_allowed_tools"])
                        if tenant.get("mcp_allowed_tools") is not None
                        else None
                    ),
                    "enable_secondary_agents": tenant.get(
                        "enable_secondary_agents", True
                    ),
                    "max_secondary_agents": tenant.get("max_secondary_agents", 3),
                    "agentic_mode_enabled": tenant.get("agentic_mode_enabled", True),
                    "max_agentic_iterations": tenant.get("max_agentic_iterations", 10),
                    "tools_requiring_approval": (
                        json.dumps(tenant["tools_requiring_approval"])
                        if tenant.get("tools_requiring_approval") is not None
                        else None
                    ),
                    "allowed_models": (
                        json.dumps(tenant["allowed_models"])
                        if tenant.get("allowed_models") is not None
                        else None
                    ),
                }

                if has_mcp_allowed_tools:
                    cursor.execute(
                        """
                        INSERT INTO ih_tenant_configs 
                        (tenant_id, tenant_name, litellm_proxy_url, litellm_api_key, mcp_server_urls, mcp_allowed_tools, enable_fallback_agent, fallback_agent_id, enable_secondary_agents, max_secondary_agents, agentic_mode_enabled, max_agentic_iterations, tools_requiring_approval, allowed_models)
                        VALUES (%(tenant_id)s, %(tenant_name)s, %(litellm_proxy_url)s, %(litellm_api_key)s, %(mcp_server_urls)s, %(mcp_allowed_tools)s, %(enable_fallback_agent)s, %(fallback_agent_id)s, %(enable_secondary_agents)s, %(max_secondary_agents)s, %(agentic_mode_enabled)s, %(max_agentic_iterations)s, %(tools_requiring_approval)s, %(allowed_models)s)
                        ON CONFLICT (tenant_id) DO UPDATE SET
                            tenant_name = EXCLUDED.tenant_name,
                            litellm_proxy_url = EXCLUDED.litellm_proxy_url,
                            litellm_api_key = EXCLUDED.litellm_api_key,
                            mcp_server_urls = EXCLUDED.mcp_server_urls,
                            mcp_allowed_tools = EXCLUDED.mcp_allowed_tools,
                            enable_fallback_agent = EXCLUDED.enable_fallback_agent,
                            fallback_agent_id = EXCLUDED.fallback_agent_id,
                            enable_secondary_agents = EXCLUDED.enable_secondary_agents,
                            max_secondary_agents = EXCLUDED.max_secondary_agents,
                            agentic_mode_enabled = EXCLUDED.agentic_mode_enabled,
                            max_agentic_iterations = EXCLUDED.max_agentic_iterations,
                            tools_requiring_approval = EXCLUDED.tools_requiring_approval,
                            allowed_models = EXCLUDED.allowed_models
                        """,
                        payload,
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO ih_tenant_configs 
                        (tenant_id, tenant_name, litellm_proxy_url, litellm_api_key, mcp_server_urls, enable_fallback_agent, fallback_agent_id, enable_secondary_agents, max_secondary_agents, agentic_mode_enabled, max_agentic_iterations, tools_requiring_approval, allowed_models)
                        VALUES (%(tenant_id)s, %(tenant_name)s, %(litellm_proxy_url)s, %(litellm_api_key)s, %(mcp_server_urls)s, %(enable_fallback_agent)s, %(fallback_agent_id)s, %(enable_secondary_agents)s, %(max_secondary_agents)s, %(agentic_mode_enabled)s, %(max_agentic_iterations)s, %(tools_requiring_approval)s, %(allowed_models)s)
                        ON CONFLICT (tenant_id) DO UPDATE SET
                            tenant_name = EXCLUDED.tenant_name,
                            litellm_proxy_url = EXCLUDED.litellm_proxy_url,
                            litellm_api_key = EXCLUDED.litellm_api_key,
                            mcp_server_urls = EXCLUDED.mcp_server_urls,
                            enable_fallback_agent = EXCLUDED.enable_fallback_agent,
                            fallback_agent_id = EXCLUDED.fallback_agent_id,
                            enable_secondary_agents = EXCLUDED.enable_secondary_agents,
                            max_secondary_agents = EXCLUDED.max_secondary_agents,
                            agentic_mode_enabled = EXCLUDED.agentic_mode_enabled,
                            max_agentic_iterations = EXCLUDED.max_agentic_iterations,
                            tools_requiring_approval = EXCLUDED.tools_requiring_approval,
                            allowed_models = EXCLUDED.allowed_models
                        """,
                        payload,
                    )

            # Exact sync: remove tenants no longer present in config.
            if tenant_ids:
                cursor.execute(
                    "DELETE FROM ih_tenant_configs WHERE NOT (tenant_id = ANY(%s))",
                    (tenant_ids,),
                )
            else:
                cursor.execute("DELETE FROM ih_tenant_configs")

            conn.commit()
            print(f"✅ Loaded {len(tenant_configs)} tenant configuration(s)")
        else:
            print(f"⚠️  Tenant config file not found: {tenant_config_file}")

        # Load agent registry
        if agents_config_file.exists():
            print(f"🤖 Loading agents from {agents_config_file.name}...")
            with open(agents_config_file) as f:
                agents = json.load(f)

            agent_ids = []
            for agent in agents:
                agent_ids.append(agent.get("agent_id"))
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
                    "agent_card": json.dumps(agent.get("agent_card")),
                    "runtime": json.dumps(agent.get("runtime")),
                    "skills": json.dumps(agent.get("skills")),
                    "supported_input_modes": agent.get("supported_input_modes"),
                    "supported_output_modes": agent.get("supported_output_modes"),
                    "description": agent.get("description"),
                    "version": agent.get("version", "1.0.0"),
                    "tags": agent.get("tags"),
                    "dependencies": agent.get("dependencies"),
                    "agent_metadata": json.dumps(agent.get("metadata", {})),
                    "marketplace_info": json.dumps(agent.get("marketplace_info", {})),
                    "status": agent.get("status", "active"),
                    "registered_at": agent.get("registered_at"),
                    "last_executed_at": agent.get("last_executed_at"),
                    "is_active": agent.get("is_active", True),
                    "enabled": agent.get("enabled", True),
                }

                # Convert Python lists/dicts to PostgreSQL compatible formats
                cursor.execute(
                    """
                    INSERT INTO agent_registry 
                    (agent_id, tenant_id, agent_name, display_name, agent_type, provider, url, protocol_version,
                     agent_card, runtime, skills, supported_input_modes, supported_output_modes, 
                     description, version, tags, dependencies, agent_metadata, marketplace_info, status, registered_at, last_executed_at, is_active, enabled)
                    VALUES (
                        %(agent_id)s, %(tenant_id)s, %(agent_name)s, %(display_name)s, %(agent_type)s, 
                        %(provider)s, %(url)s, %(protocol_version)s, %(agent_card)s, 
                        %(runtime)s, %(skills)s, %(supported_input_modes)s,
                        %(supported_output_modes)s, %(description)s, %(version)s, %(tags)s,
                        %(dependencies)s, %(agent_metadata)s, %(marketplace_info)s, %(status)s, %(registered_at)s, %(last_executed_at)s, %(is_active)s, %(enabled)s
                    )
                    ON CONFLICT (agent_id) DO UPDATE SET
                        tenant_id = EXCLUDED.tenant_id,
                        agent_name = EXCLUDED.agent_name,
                        display_name = EXCLUDED.display_name,
                        agent_type = EXCLUDED.agent_type,
                        provider = EXCLUDED.provider,
                        url = EXCLUDED.url,
                        protocol_version = EXCLUDED.protocol_version,
                        agent_card = EXCLUDED.agent_card,
                        runtime = EXCLUDED.runtime,
                        skills = EXCLUDED.skills,
                        supported_input_modes = EXCLUDED.supported_input_modes,
                        supported_output_modes = EXCLUDED.supported_output_modes,
                        description = EXCLUDED.description,
                        version = EXCLUDED.version,
                        tags = EXCLUDED.tags,
                        dependencies = EXCLUDED.dependencies,
                        agent_metadata = EXCLUDED.agent_metadata,
                        marketplace_info = EXCLUDED.marketplace_info,
                        status = EXCLUDED.status,
                        registered_at = EXCLUDED.registered_at,
                        last_executed_at = EXCLUDED.last_executed_at,
                        is_active = EXCLUDED.is_active,
                        enabled = EXCLUDED.enabled
                """,
                    agent_data,
                )

            # Exact sync: remove agents no longer present in config.
            valid_agent_ids = [agent_id for agent_id in agent_ids if agent_id]
            if valid_agent_ids:
                cursor.execute(
                    "DELETE FROM agent_registry WHERE NOT (agent_id = ANY(%s))",
                    (valid_agent_ids,),
                )
            else:
                cursor.execute("DELETE FROM agent_registry")

            conn.commit()
            print(f"✅ Loaded {len(agents)} agent(s)")
        else:
            print(f"⚠️  Agent config file not found: {agents_config_file}")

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
        "--seed-only",
        action="store_true",
        help="Only seed/update data from config files; do not create database or run schema",
    )
    args = parser.parse_args()

    # Load .env file
    load_env_file()

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Get configuration
    config = get_db_config()

    # Seed-only mode: useful for environment bootstrap after Alembic has created schema.
    if args.seed_only:
        # In seed-only mode, connect directly to the target DB from DATABASE_URL.
        if not test_connection(config, use_admin_database=False):
            sys.exit(1)
        if not load_sample_data(config, load_samples=not args.no_samples):
            sys.exit(1)
        return

    # Test connection (admin DB) for create-db/schema flow.
    if not test_connection(config, use_admin_database=True):
        sys.exit(1)

    # Create database
    if not create_database_if_not_exists(config):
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
