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
        print(f"🧪 Testing PostgreSQL connection to database '{target}'...")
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

    print(f"📂 Looking for config files in: {config_dir}")

    try:
        conn = psycopg2.connect(**config)
        cursor = conn.cursor()

        # Load tenant configs
        if tenant_config_file.exists():
            print(f"📋 Loading tenant configurations from {tenant_config_file.name}...")
            with open(tenant_config_file) as f:
                tenant_configs = json.load(f)

            for tenant in tenant_configs:
                cursor.execute(
                    """
                    INSERT INTO ih_tenant_configs 
                    (tenant_id, tenant_name, litellm_proxy_url, litellm_api_key, mcp_server_urls, enable_fallback_agent, fallback_agent_id, enable_secondary_agents, max_secondary_agents, allowed_models)
                    VALUES (%(tenant_id)s, %(tenant_name)s, %(litellm_proxy_url)s, %(litellm_api_key)s, %(mcp_server_urls)s, %(enable_fallback_agent)s, %(fallback_agent_id)s, %(enable_secondary_agents)s, %(max_secondary_agents)s, %(allowed_models)s)
                    ON CONFLICT (tenant_id) DO UPDATE SET
                        tenant_name = EXCLUDED.tenant_name,
                        litellm_proxy_url = EXCLUDED.litellm_proxy_url,
                        litellm_api_key = EXCLUDED.litellm_api_key,
                        mcp_server_urls = EXCLUDED.mcp_server_urls,
                        enable_fallback_agent = EXCLUDED.enable_fallback_agent,
                        fallback_agent_id = EXCLUDED.fallback_agent_id,
                        enable_secondary_agents = EXCLUDED.enable_secondary_agents,
                        max_secondary_agents = EXCLUDED.max_secondary_agents,
                        allowed_models = EXCLUDED.allowed_models
                    WHERE
                        ih_tenant_configs.tenant_name IS DISTINCT FROM EXCLUDED.tenant_name OR
                        ih_tenant_configs.litellm_proxy_url IS DISTINCT FROM EXCLUDED.litellm_proxy_url OR
                        ih_tenant_configs.litellm_api_key IS DISTINCT FROM EXCLUDED.litellm_api_key OR
                        ih_tenant_configs.mcp_server_urls IS DISTINCT FROM EXCLUDED.mcp_server_urls OR
                        ih_tenant_configs.enable_fallback_agent IS DISTINCT FROM EXCLUDED.enable_fallback_agent OR
                        ih_tenant_configs.fallback_agent_id IS DISTINCT FROM EXCLUDED.fallback_agent_id OR
                        ih_tenant_configs.enable_secondary_agents IS DISTINCT FROM EXCLUDED.enable_secondary_agents OR
                        ih_tenant_configs.max_secondary_agents IS DISTINCT FROM EXCLUDED.max_secondary_agents OR
                        ih_tenant_configs.allowed_models IS DISTINCT FROM EXCLUDED.allowed_models
                """,
                    {
                        **tenant,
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
                    "status": agent.get("status", "active"),
                    "registered_at": agent.get("registered_at"),
                    "is_active": agent.get("is_active", True),
                }

                # Convert Python lists/dicts to PostgreSQL compatible formats
                cursor.execute(
                    """
                    INSERT INTO agent_registry 
                    (agent_id, tenant_id, agent_name, display_name, agent_type, provider, url, protocol_version,
                     agent_card, runtime, skills, supported_input_modes, supported_output_modes, 
                     description, version, tags, dependencies, agent_metadata, status, registered_at, is_active)
                    VALUES (
                        %(agent_id)s, %(tenant_id)s, %(agent_name)s, %(display_name)s, %(agent_type)s, 
                        %(provider)s, %(url)s, %(protocol_version)s, %(agent_card)s, 
                        %(runtime)s, %(skills)s, %(supported_input_modes)s,
                        %(supported_output_modes)s, %(description)s, %(version)s, %(tags)s,
                        %(dependencies)s, %(agent_metadata)s, %(status)s, %(registered_at)s, %(is_active)s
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
                        status = EXCLUDED.status,
                        registered_at = EXCLUDED.registered_at,
                        is_active = EXCLUDED.is_active
                    WHERE
                        agent_registry.tenant_id IS DISTINCT FROM EXCLUDED.tenant_id OR
                        agent_registry.agent_name IS DISTINCT FROM EXCLUDED.agent_name OR
                        agent_registry.display_name IS DISTINCT FROM EXCLUDED.display_name OR
                        agent_registry.agent_type IS DISTINCT FROM EXCLUDED.agent_type OR
                        agent_registry.provider IS DISTINCT FROM EXCLUDED.provider OR
                        agent_registry.url IS DISTINCT FROM EXCLUDED.url OR
                        agent_registry.protocol_version IS DISTINCT FROM EXCLUDED.protocol_version OR
                        agent_registry.agent_card IS DISTINCT FROM EXCLUDED.agent_card OR
                        agent_registry.runtime IS DISTINCT FROM EXCLUDED.runtime OR
                        agent_registry.skills IS DISTINCT FROM EXCLUDED.skills OR
                        agent_registry.supported_input_modes IS DISTINCT FROM EXCLUDED.supported_input_modes OR
                        agent_registry.supported_output_modes IS DISTINCT FROM EXCLUDED.supported_output_modes OR
                        agent_registry.description IS DISTINCT FROM EXCLUDED.description OR
                        agent_registry.version IS DISTINCT FROM EXCLUDED.version OR
                        agent_registry.tags IS DISTINCT FROM EXCLUDED.tags OR
                        agent_registry.dependencies IS DISTINCT FROM EXCLUDED.dependencies OR
                        agent_registry.agent_metadata IS DISTINCT FROM EXCLUDED.agent_metadata OR
                        agent_registry.status IS DISTINCT FROM EXCLUDED.status OR
                        agent_registry.registered_at IS DISTINCT FROM EXCLUDED.registered_at OR
                        agent_registry.is_active IS DISTINCT FROM EXCLUDED.is_active
                """,
                    agent_data,
                )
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
