#!/usr/bin/env python3
"""
Transform external riai_agent_manifest.json to internal sample_agents.json format.

This script maps fields from the external team's agent manifest template
to our internal agent registry format, derives missing values, and reports
any required information that cannot be determined.

USAGE:
    Basic transformation (output to stdout):
        python transform_agent_manifest.py <manifest.json>
    
    Save to file:
        python transform_agent_manifest.py <manifest.json> -o output.json
    
    Append to existing sample_agents.json:
        python transform_agent_manifest.py <manifest.json> --append config/sample_agents.json
    
    Load directly to database:
        python transform_agent_manifest.py <manifest.json> --load-db
    
    Show transformation report:
        python transform_agent_manifest.py <manifest.json> --report
    
    Combine options:
        python transform_agent_manifest.py <manifest.json> -o output.json --load-db --report
    
    With marketplace info:
        python transform_agent_manifest.py <manifest.json> --marketplace config/example_marketplace_agents.json --load-db

REQUIREMENTS:
    - Filled riai_agent_manifest.json (not the template with empty values)
    - DATABASE_URL environment variable set (for --load-db option)
    - psycopg2 installed (for --load-db option)
    - example_marketplace_agents.json (optional, for marketplace_info field)

EXAMPLE:
    python src/reinvention_ai_integration_hub/helpers/transform_agent_manifest.py \\
        config/my_agent_manifest.json --load-db --report
"""

import json
import argparse
import re
import sys
import os
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from pathlib import Path

# Try to import database modules (optional for CLI usage)
IMPORTS_AVAILABLE = False
IMPORT_ERROR = None

def _try_import_db_modules():
    """Dynamically import database modules to avoid circular dependencies."""
    global IMPORTS_AVAILABLE, IMPORT_ERROR
    try:
        # Get project root
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent.parent.parent
        
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        # Import directly without going through __init__
        import importlib.util
        
        # Import repository
        repo_path = project_root / "src" / "reinvention_ai_integration_hub" / "repositories" / "agent_registry_repository.py"
        spec = importlib.util.spec_from_file_location("agent_registry_repository", repo_path)
        repo_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(repo_module)
        
        # Import models
        models_path = project_root / "src" / "reinvention_ai_integration_hub" / "models" / "agent_registry.py"
        spec = importlib.util.spec_from_file_location("agent_registry_models", models_path)
        models_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(models_module)
        
        # Import database
        db_path = project_root / "src" / "reinvention_ai_integration_hub" / "tenantconfig" / "database.py"
        spec = importlib.util.spec_from_file_location("database", db_path)
        db_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(db_module)
        
        IMPORTS_AVAILABLE = True
        return repo_module, models_module, db_module
        
    except Exception as e:
        IMPORT_ERROR = str(e)
        return None, None, None


class AgentManifestTransformer:
    """Transform riai_agent_manifest.json to sample_agents.json format."""
    
    # Map external provider names to our internal provider names
    PROVIDER_MAPPING = {
        "aws bedrock": "aws_bedrock",
        "azure ai": "azure_ai",
        "google vertex ai": "google_vertexai",
        "openai": "openai",
        "anthropic": "anthropic",
    }
    
    # Map asset types to agent types
    ASSET_TYPE_MAPPING = {
        "agent": "framework",
        "mcp": "mcp",
        "product": "framework",
        "skill": "framework",
    }
    
    def __init__(self, marketplace_agents: Optional[List[Dict[str, Any]]] = None):
        self.missing_fields = []
        self.derived_fields = []
        self.warnings = []
        self.marketplace_agents = marketplace_agents or []
    
    def transform(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Transform manifest to agent registry format."""
        self.missing_fields = []
        self.derived_fields = []
        self.warnings = []
        
        agent = {}
        
        # Core identifiers
        agent["agent_id"] = self._get_agent_id(manifest)
        agent["agent_name"] = self._get_agent_name(manifest)
        agent["display_name"] = self._get_display_name(manifest)
        agent["agent_type"] = self._get_agent_type(manifest)
        agent["provider"] = self._get_provider(manifest)
        
        # URL and protocol
        agent["url"] = self._get_url(manifest)
        agent["protocol_version"] = self._get_protocol_version(manifest)
        
        # Agent card (comprehensive metadata)
        agent["agent_card"] = self._build_agent_card(manifest)
        
        # Runtime configuration
        agent["runtime"] = self._build_runtime_config(manifest)
        
        # Skills
        agent["skills"] = self._get_skills(manifest)
        
        # Input/Output modes
        agent["supported_input_modes"] = self._get_input_modes(manifest)
        agent["supported_output_modes"] = self._get_output_modes(manifest)
        
        # Metadata
        agent["description"] = manifest.get("description", "")
        agent["version"] = manifest.get("version", "1.0.0")
        agent["tags"] = self._get_tags(manifest)
        agent["metadata"] = manifest.get("metadata", {})
        
        # Status and timestamps
        agent["status"] = "active"
        agent["registered_at"] = datetime.now(timezone.utc).isoformat()
        agent["last_executed_at"] = None
        agent["is_active"] = True
        
        # Marketplace info (if available)
        agent["marketplace_info"] = self._get_marketplace_info(manifest)
        
        return agent
    
    def _get_agent_id(self, manifest: Dict[str, Any]) -> str:
        """Generate or extract agent_id."""
        # Try to derive from stepName
        step_name = manifest.get("stepName", "")
        if step_name:
            # Convert to lowercase with hyphens and add suffix
            agent_id = step_name.lower().replace(" ", "-").replace("_", "-")
            agent_id = f"{agent_id}-001"
            self.derived_fields.append(f"agent_id derived from stepName: {agent_id}")
            return agent_id
        
        self.missing_fields.append("agent_id (no stepName found)")
        return "unknown-agent-001"
    
    def _get_agent_name(self, manifest: Dict[str, Any]) -> str:
        """Get agent name from stepName."""
        agent_name = manifest.get("stepName", "")
        if not agent_name:
            self.missing_fields.append("agent_name (stepName is empty)")
            return "Unknown Agent"
        return agent_name
    
    def _get_display_name(self, manifest: Dict[str, Any]) -> str:
        """Get display name (same as agent_name)."""
        return self._get_agent_name(manifest)
    
    def _get_agent_type(self, manifest: Dict[str, Any]) -> str:
        """Determine agent type from assetType."""
        asset_type = manifest.get("assetType", "").lower()
        
        if asset_type in self.ASSET_TYPE_MAPPING:
            agent_type = self.ASSET_TYPE_MAPPING[asset_type]
            self.derived_fields.append(f"agent_type derived from assetType: {agent_type}")
            return agent_type
        
        # Default to framework
        self.warnings.append(f"Unknown assetType '{asset_type}', defaulting to 'framework'")
        return "framework"
    
    def _get_provider(self, manifest: Dict[str, Any]) -> str:
        """Determine provider from environment or runtime."""
        # Try environment.provider first
        provider = manifest.get("environment", {}).get("provider", "")
        
        if not provider:
            # Try runtime.runtime_platforms.selected
            provider = manifest.get("runtime", {}).get("runtime_platforms", {}).get("selected", "")
        
        if provider:
            provider_key = provider.lower()
            if provider_key in self.PROVIDER_MAPPING:
                mapped_provider = self.PROVIDER_MAPPING[provider_key]
                self.derived_fields.append(f"provider mapped from '{provider}' to '{mapped_provider}'")
                return mapped_provider
        
        self.missing_fields.append("provider (not found in environment or runtime)")
        return "unknown_provider"
    
    def _get_url(self, manifest: Dict[str, Any]) -> str:
        """Get base URL from deployment configuration."""
        # Try deployment.service_endpoint.base_url
        url = manifest.get("deployment", {}).get("service_endpoint", {}).get("base_url", "")
        
        if url:
            return url
        
        # Try packaging.entrypoint with protocol
        entrypoint_type = manifest.get("packaging", {}).get("entrypoint", {}).get("type", "")
        if entrypoint_type:
            self.warnings.append(f"URL not found, only entrypoint type available: {entrypoint_type}")
        
        self.missing_fields.append("url (deployment.service_endpoint.base_url)")
        return ""
    
    def _get_protocol_version(self, manifest: Dict[str, Any]) -> str:
        """Get or derive protocol version."""
        # Could be in various places, default to 1.0
        version = manifest.get("version", "1.0.0")
        protocol_version = version.split(".")[0] + ".0"
        self.derived_fields.append(f"protocol_version derived from version: {protocol_version}")
        return protocol_version
    
    def _build_agent_card(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Build comprehensive agent card."""
        card = {}
        
        card["name"] = manifest.get("stepName", "Unknown Agent")
        card["description"] = manifest.get("description", "")
        card["provider"] = manifest.get("environment", {}).get("provider", "Unknown")
        card["url"] = self._get_url(manifest)
        card["version"] = manifest.get("version", "1.0.0")
        
        # Documentation URL
        docs_url = manifest.get("catalogPolicies", {}).get("documentation", {}).get("apiDocumentation", "")
        if not docs_url:
            docs_url = card["url"] + "/docs" if card["url"] else ""
            if docs_url:
                self.derived_fields.append(f"documentationUrl derived: {docs_url}")
        card["documentationUrl"] = docs_url
        
        # Model information
        card["model"] = self._build_model_info(manifest)
        
        # Capabilities
        card["capabilities"] = {
            "streaming": True,  # Default assumption
            "pushNotifications": False,
            "stateTransitionHistory": True
        }
        
        # Authentication
        auth_config = manifest.get("deployment", {}).get("hasUI", {}).get("config", {}).get("authentication", {})
        auth_type = auth_config.get("type", "Bearer")
        card["authentication"] = {
            "schemes": [auth_type] if auth_type else ["Bearer"]
        }
        
        # Pricing (from roiAndValue)
        card["pricing"] = self._build_pricing_info(manifest)
        
        # Industry and region
        card["industry"] = manifest.get("category", [{}])[0].get("values", []) if manifest.get("category") else []
        if not card["industry"]:
            card["industry"] = manifest.get("domain", [])
        
        regions = manifest.get("region", [])
        if not regions:
            regions = ["us-east-1"]  # Default
            self.derived_fields.append("region defaulted to ['us-east-1']")
        card["region"] = regions
        
        # Skills from input_output or capabilities
        card["skills"] = self._build_skills_for_card(manifest)
        
        # Input/output modes
        card["defaultInputModes"] = self._get_input_modes(manifest)
        card["defaultOutputModes"] = self._get_output_modes(manifest)
        
        return card
    
    def _build_model_info(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Build model information."""
        model_deployment = manifest.get("environment", {}).get("model_deployment", "")
        api_version = manifest.get("environment", {}).get("api_version", "")
        
        model = {
            "name": model_deployment if model_deployment else "Unknown Model",
            "version": api_version if api_version else "latest",
            "type": "large-language-model",
            "contextWindow": 200000,  # Default
            "maxOutputTokens": manifest.get("environment", {}).get("configuration", {}).get("max_tokens", 8192),
            "supportedLanguages": ["en"]  # Default
        }
        
        if not model_deployment:
            self.missing_fields.append("model name (environment.model_deployment)")
        
        return model
    
    def _build_pricing_info(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Build pricing information from roiAndValue."""
        roi = manifest.get("roiAndValue", {})
        pricing_info = roi.get("pricing", {})
        
        pricing = {
            "model": pricing_info.get("pricingModel", "pay-per-use"),
            "currency": "USD",
            "ratePerRequest": float(pricing_info.get("pricePerRun", 0.001)) if pricing_info.get("pricePerRun") else 0.001,
            "ratePerToken": 0.00002,  # Default
            "freeTrialAvailable": True
        }
        
        return pricing
    
    def _build_skills_for_card(self, manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build skills list for agent card."""
        skills = []
        
        # Check capabilities field
        capabilities = manifest.get("capabilities", [])
        if capabilities:
            for cap in capabilities:
                skill = {
                    "id": cap.lower().replace(" ", "-"),
                    "name": cap,
                    "description": f"Capability: {cap}",
                    "inputModes": ["text"],
                    "outputModes": ["text"],
                    "examples": [f"Use {cap}"]
                }
                skills.append(skill)
        
        # If no capabilities, create generic skill
        if not skills:
            skills.append({
                "id": "generic",
                "name": "Generic Processing",
                "description": "General purpose processing capability",
                "inputModes": ["text"],
                "outputModes": ["text"],
                "examples": ["Process request"]
            })
            self.derived_fields.append("skills derived as generic (no capabilities specified)")
        
        return skills
    
    def _build_runtime_config(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Build runtime configuration."""
        runtime = {}
        
        # Type and protocol
        runtime["type"] = self._get_provider(manifest)
        runtime["protocol"] = manifest.get("packaging", {}).get("entrypoint", {}).get("type", "http")
        
        # HTTP configuration
        deployment = manifest.get("deployment", {})
        service_endpoint = deployment.get("service_endpoint", {})
        invocation_endpoint = deployment.get("invocation_endpoint", {})
        
        http_config = {}
        http_config["base_url"] = service_endpoint.get("base_url", "")
        
        # Endpoints
        execute_path = invocation_endpoint.get("route", "/api/query")
        http_config["endpoints"] = {
            "execute": {
                "path": execute_path
            }
        }
        
        # HTTP method
        input_methods = manifest.get("input_output", {}).get("input", {}).get("methods", ["POST"])
        http_config["http_method"] = input_methods[0] if input_methods else "POST"
        
        # Headers
        content_type = manifest.get("input_output", {}).get("input", {}).get("content_type", "application/json")
        headers = {
            "Content-Type": content_type,
            "Accept": "application/json"
        }
        
        # Authentication headers
        auth_config = deployment.get("hasUI", {}).get("config", {}).get("authentication", {})
        if auth_config.get("headerName"):
            header_name = auth_config["headerName"]
            prefix = auth_config.get("prefix", "")
            headers[header_name] = f"{prefix} <token>" if prefix else "<token>"
        
        # API key from environment or secrets
        api_key = manifest.get("environment", {}).get("api_key", "")
        secrets = manifest.get("packaging", {}).get("secrets", {}).get("required", [])
        if secrets:
            api_key_secret = next((s for s in secrets if "api" in s.get("name", "").lower()), None)
            if api_key_secret:
                headers["X-API-KEY"] = "<api_key>"
        
        http_config["headers"] = headers
        
        # Timeout
        timeout = service_endpoint.get("timeout", {})
        timeout_seconds = timeout.get("read_seconds", 300)
        http_config["timeout"] = int(timeout_seconds) if timeout_seconds else 300
        
        # Auth configuration
        auth_type = "api_key"  # Default
        if auth_config:
            auth_type_manifest = auth_config.get("type", "api_key")
            auth_type = auth_type_manifest
        
        http_config["auth"] = {
            "type": auth_type,
            "api_key": api_key if api_key else "<api_key>"
        }
        
        runtime["http_config"] = http_config
        
        # Input/Output schemas
        input_output = manifest.get("input_output", {})
        
        # Input schema
        input_params = input_output.get("input", {}).get("input_parameters", {})
        input_schema = {}
        for param in input_params.get("required", []):
            param_name = param.get("name", "query")
            input_schema[param_name] = {
                "type": param.get("type", "string").lower(),
                "required": True,
                "description": param.get("description", "")
            }
        
        if not input_schema:
            input_schema = {
                "query": {
                    "type": "string",
                    "required": True,
                    "description": "The query or instruction for the agent"
                }
            }
            self.derived_fields.append("input_schema defaulted to 'query' parameter")
        
        runtime["input_schema"] = input_schema
        
        # Output schema
        output_schema_manifest = input_output.get("output", {}).get("output_schema", {})
        output_schema = {}
        if output_schema_manifest.get("properties"):
            for prop_name, prop_info in output_schema_manifest["properties"].items():
                output_schema[prop_name] = {
                    "type": prop_info.get("type", "string"),
                    "description": prop_info.get("description", "")
                }
        
        if not output_schema:
            output_schema = {
                "response": {
                    "type": "string",
                    "description": "The agent's response"
                }
            }
            self.derived_fields.append("output_schema defaulted to 'response' field")
        
        runtime["output_schema"] = output_schema
        
        return runtime
    
    def _get_skills(self, manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract skills from manifest."""
        skills = []
        
        capabilities = manifest.get("capabilities", [])
        for cap in capabilities:
            skill = {
                "id": cap.lower().replace(" ", "-"),
                "name": cap,
                "description": f"Capability: {cap}"
            }
            skills.append(skill)
        
        if not skills:
            skills = [{
                "id": "generic",
                "name": "Generic Processing",
                "description": "General purpose processing capability"
            }]
        
        return skills
    
    def _get_input_modes(self, manifest: Dict[str, Any]) -> List[str]:
        """Determine supported input modes."""
        # Check input_output.input.content_type
        content_type = manifest.get("input_output", {}).get("input", {}).get("content_type", "")
        
        modes = ["text"]  # Default
        
        if "multipart" in content_type.lower():
            modes.extend(["image", "file"])
            self.derived_fields.append("input_modes derived from multipart content-type")
        
        return modes
    
    def _get_output_modes(self, manifest: Dict[str, Any]) -> List[str]:
        """Determine supported output modes."""
        # Usually text, could be inferred from output schema
        output_schema = manifest.get("input_output", {}).get("output", {}).get("output_schema", {})
        
        modes = ["text"]  # Default
        
        # Could extend based on schema analysis
        return modes
    
    def _get_tags(self, manifest: Dict[str, Any]) -> List[str]:
        """Generate tags from various fields."""
        tags = []
        
        # From capabilities
        tags.extend([cap.lower().replace(" ", "-") for cap in manifest.get("capabilities", [])])
        
        # From domain
        tags.extend([d.lower() for d in manifest.get("domain", [])])
        
        # From asset type
        asset_type = manifest.get("assetType", "")
        if asset_type:
            tags.append(asset_type.lower())
        
        # Remove duplicates
        tags = list(set(tags))
        
        if not tags:
            tags = ["general"]
            self.derived_fields.append("tags defaulted to ['general']")
        
        return tags
    
    def _get_marketplace_info(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Match and retrieve marketplace info for this agent."""
        if not self.marketplace_agents:
            self.warnings.append("No marketplace agents provided, marketplace_info will be empty")
            return {}
        
        # Try to match by stepName
        step_name = manifest.get("stepName", "")
        if not step_name:
            self.warnings.append("No stepName found, cannot match marketplace info")
            return {}
        
        # Find matching marketplace agent
        for marketplace_agent in self.marketplace_agents:
            if marketplace_agent.get("stepName") == step_name:
                self.derived_fields.append(f"marketplace_info matched for '{step_name}'")
                return marketplace_agent
        
        self.warnings.append(f"No marketplace info found for agent '{step_name}'")
        return {}
    
    def get_report(self) -> str:
        """Generate transformation report."""
        report = []
        
        if self.derived_fields:
            report.append("=== DERIVED FIELDS ===")
            for field in self.derived_fields:
                report.append(f"✓ {field}")
            report.append("")
        
        if self.warnings:
            report.append("=== WARNINGS ===")
            for warning in self.warnings:
                report.append(f"⚠ {warning}")
            report.append("")
        
        if self.missing_fields:
            report.append("=== MISSING FIELDS (REQUIRED) ===")
            for field in self.missing_fields:
                report.append(f"✗ {field}")
            report.append("")
        
        return "\n".join(report)


def load_agent_to_database(agent_data: Dict[str, Any]) -> bool:
    """
    Load the transformed agent into the database using psycopg2 directly.
    
    Args:
        agent_data: The transformed agent dictionary
        
    Returns:
        True if successful, False otherwise
    """
    try:
        import psycopg2
        import json as json_module
    except ImportError:
        print("Error: psycopg2 not installed. Install with: pip install psycopg2-binary")
        return False
    
    try:
        # Load environment variables
        from dotenv import load_dotenv
        load_dotenv()
        
        import os
        from urllib.parse import urlparse
        
        # Get DATABASE_URL from environment
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            print("Error: DATABASE_URL environment variable not set")
            return False
        
        # Parse DATABASE_URL
        parsed = urlparse(database_url)
        
        db_params = {
            'host': parsed.hostname or 'localhost',
            'port': parsed.port or 5432,
            'database': parsed.path.lstrip('/'),
            'user': parsed.username or 'postgres',
            'password': parsed.password or ''
        }
        
        print(f"Connecting to database: {db_params['database']}@{db_params['host']}...")
        
        # Connect to database
        conn = psycopg2.connect(**db_params)
        cur = conn.cursor()
        
        # Check if marketplace_info column exists, create if not
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'agent_registry' 
            AND column_name = 'marketplace_info'
        """)
        
        if not cur.fetchone():
            print("⚙️  Creating marketplace_info column...")
            cur.execute("""
                ALTER TABLE agent_registry 
                ADD COLUMN marketplace_info JSONB DEFAULT '{}'::jsonb
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_agent_registry_marketplace_info 
                ON agent_registry USING GIN (marketplace_info)
            """)
            conn.commit()
            print("✅ marketplace_info column created")
        
        # Check if agent exists
        cur.execute("SELECT agent_id FROM agent_registry WHERE agent_id = %s", (agent_data['agent_id'],))
        existing = cur.fetchone()
        
        if existing:
            print(f"⚠️  Agent '{agent_data['agent_id']}' already exists in database.")
            print(f"    Please delete it first or use a different agent_id.")
            cur.close()
            conn.close()
            return False
        
        # Insert agent
        insert_sql = """
            INSERT INTO agent_registry (
                agent_id, agent_name, display_name, agent_type, provider, url, protocol_version,
                agent_card, runtime, skills, supported_input_modes, supported_output_modes,
                description, version, tags, agent_metadata, status, registered_at, last_executed_at, is_active,
                marketplace_info
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                %s::jsonb, %s::jsonb, %s::jsonb, %s::text[], %s::text[],
                %s, %s, %s::text[], %s::jsonb, %s, %s, %s, %s,
                %s::jsonb
            )
        """
        
        cur.execute(insert_sql, (
            agent_data.get('agent_id'),
            agent_data.get('agent_name'),
            agent_data.get('display_name'),
            agent_data.get('agent_type'),
            agent_data.get('provider'),
            agent_data.get('url'),
            agent_data.get('protocol_version'),
            json.dumps(agent_data.get('agent_card', {})),
            json.dumps(agent_data.get('runtime', {})),
            json.dumps(agent_data.get('skills', [])),
            agent_data.get('supported_input_modes', []),  # Pass as list for text[]
            agent_data.get('supported_output_modes', []),  # Pass as list for text[]
            agent_data.get('description'),
            agent_data.get('version'),
            agent_data.get('tags', []),  # Pass as list for text[]
            json.dumps(agent_data.get('metadata', {})),
            agent_data.get('status', 'active'),
            agent_data.get('registered_at'),
            agent_data.get('last_executed_at'),
            agent_data.get('is_active', True),
            json.dumps(agent_data.get('marketplace_info', {}))
        ))
        
        conn.commit()
        
        print(f"✅ Successfully loaded agent '{agent_data['agent_id']}' to database!")
        print(f"   - Name: {agent_data['agent_name']}")
        print(f"   - Type: {agent_data['agent_type']}")
        print(f"   - Provider: {agent_data['provider']}")
        print(f"   - URL: {agent_data['url']}")
        
        cur.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error loading agent to database: {e}")
        import traceback
        traceback.print_exc()
        return False


async def process_all_marketplace_agents(args):
    """Process all agents from marketplace file."""
    marketplace_path = Path(args.marketplace)
    if not marketplace_path.exists():
        print(f"Error: Marketplace file not found: {args.marketplace}")
        return 1
    
    try:
        with open(marketplace_path, 'r') as f:
            marketplace_agents = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in marketplace file: {e}")
        return 1
    
    if not isinstance(marketplace_agents, list):
        print("Error: Marketplace file must contain an array of agents")
        return 1
    
    print(f"📦 Processing {len(marketplace_agents)} agents from {args.marketplace}\n")
    
    results = []
    success_count = 0
    failure_count = 0
    
    for idx, manifest in enumerate(marketplace_agents, 1):
        agent_name = manifest.get('stepName', f'Agent {idx}')
        print(f"[{idx}/{len(marketplace_agents)}] Processing: {agent_name}")
        
        # Transform
        transformer = AgentManifestTransformer(marketplace_agents=marketplace_agents)
        agent = transformer.transform(manifest)
        results.append(agent)
        
        # Load to database if requested
        if args.load_db:
            success = load_agent_to_database(agent)
            if success:
                success_count += 1
                print(f"  ✅ Loaded to database")
            else:
                failure_count += 1
                print(f"  ❌ Failed to load")
        
        # Show report if requested
        if args.report:
            report = transformer.get_report()
            if report.strip():
                print(f"  Report:\n{report}")
        
        print()
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n📄 All {len(results)} agents written to {args.output}")
    elif args.append:
        append_path = Path(args.append)
        if append_path.exists():
            with open(append_path, 'r') as f:
                existing_agents = json.load(f)
        else:
            existing_agents = []
        
        existing_ids = {a["agent_id"] for a in existing_agents}
        new_agents = [a for a in results if a["agent_id"] not in existing_ids]
        
        existing_agents.extend(new_agents)
        
        with open(append_path, 'w') as f:
            json.dump(existing_agents, f, indent=2)
        
        print(f"\n📄 Added {len(new_agents)} new agents to {args.append}")
        if len(new_agents) < len(results):
            print(f"  ⚠️  Skipped {len(results) - len(new_agents)} duplicate agent_id(s)")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"PROCESSING COMPLETE")
    print(f"{'='*60}")
    print(f"Total agents processed: {len(results)}")
    if args.load_db:
        print(f"Successfully loaded: {success_count}")
        print(f"Failed to load: {failure_count}")
    
    return 0 if failure_count == 0 else 1


def strip_json_comments(json_str: str) -> str:
    """Remove JavaScript-style comments from JSON string."""
    lines = json_str.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # Remove inline comments (// ...)
        if '//' in line:
            # Find the position of //
            comment_pos = line.find('//')
            # Check if // is inside a string by counting quotes before it
            before_comment = line[:comment_pos]
            # Simple check: if odd number of unescaped quotes, it's inside a string
            quote_count = before_comment.count('"') - before_comment.count('\\"')
            if quote_count % 2 == 0:
                # Not inside a string, remove the comment
                line = line[:comment_pos].rstrip()
        
        # Add the line if it's not empty after stripping
        stripped = line.rstrip()
        if stripped:
            cleaned_lines.append(stripped)
    
    json_str = '\n'.join(cleaned_lines)
    
    # Remove multi-line comments (/* ... */)
    json_str = re.sub(r'/\*.*?\*/', '', json_str, flags=re.DOTALL)
    
    # More aggressive trailing comma removal
    # Remove commas before closing braces/brackets with any amount of whitespace
    while True:
        new_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
        if new_str == json_str:
            break
        json_str = new_str
    
    return json_str


async def async_main():
    parser = argparse.ArgumentParser(
        description="Transform riai_agent_manifest.json to sample_agents.json format"
    )
    parser.add_argument(
        "manifest_file",
        nargs="?",
        help="Path to riai_agent_manifest.json file (optional if --marketplace is provided)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all agents from marketplace file"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file path (default: stdout)"
    )
    parser.add_argument(
        "--append",
        help="Append to existing sample_agents.json file"
    )
    parser.add_argument(
        "--marketplace",
        help="Path to example_marketplace_agents.json file (for marketplace_info field)"
    )
    parser.add_argument(
        "--load-db",
        action="store_true",
        help="Load the transformed agent directly into the database"
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Show transformation report"
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.manifest_file and not args.marketplace:
        print("Error: Either manifest_file or --marketplace must be provided")
        print("\nExamples:")
        print("  # Use marketplace file directly for all agents:")
        print("  python transform_agent_manifest.py --marketplace config/example_marketplace_agents.json --all --load-db")
        print("\n  # Transform single manifest with marketplace augmentation:")
        print("  python transform_agent_manifest.py config/my_manifest.json --marketplace config/example_marketplace_agents.json")
        return 1
    
    # If --all flag is set, use marketplace file as source for all agents
    if args.all:
        if not args.marketplace:
            print("Error: --all flag requires --marketplace parameter")
            return 1
        return await process_all_marketplace_agents(args)
    
    # Read manifest
    manifest_path = Path(args.manifest_file)
    if not manifest_path.exists():
        print(f"Error: Manifest file not found: {args.manifest_file}")
        return 1
    
    with open(manifest_path, 'r') as f:
        json_content = f.read()
    
    # Strip comments and parse JSON
    try:
        json_content = strip_json_comments(json_content)
        manifest = json.loads(json_content)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in manifest file at line {e.lineno}, column {e.colno}")
        print(f"Message: {e.msg}")
        print(f"\nThe manifest file appears to be a template with placeholders.")
        print(f"Please fill in the required fields before using this tool, or use a properly filled manifest file.")
        print(f"\nTip: All empty string values (\"\") should be replaced with actual values.")
        return 1
    
    # Load marketplace agents if provided
    marketplace_agents = []
    if args.marketplace:
        marketplace_path = Path(args.marketplace)
        if marketplace_path.exists():
            try:
                with open(marketplace_path, 'r') as f:
                    marketplace_agents = json.load(f)
                print(f"📦 Loaded {len(marketplace_agents)} marketplace agents from {args.marketplace}")
            except json.JSONDecodeError as e:
                print(f"⚠️  Warning: Invalid JSON in marketplace file: {e}")
                print(f"    Continuing without marketplace info...")
        else:
            print(f"⚠️  Warning: Marketplace file not found: {args.marketplace}")
            print(f"    Continuing without marketplace info...")
    
    # Transform
    transformer = AgentManifestTransformer(marketplace_agents=marketplace_agents)
    agent = transformer.transform(manifest)
    
    # Load to database if requested
    if args.load_db:
        print("\n📊 Loading agent to database...")
        success = load_agent_to_database(agent)  # Changed from await
        
        if success:
            print(f"\n✅ Agent '{agent['agent_id']}' successfully loaded to database!")
        else:
            print(f"\n❌ Failed to load agent to database.")
            if not (args.output or args.append):
                # If not saving to file, show the JSON so it's not lost
                print("\n📄 Agent JSON:")
                print(json.dumps(agent, indent=2))
            return 1
    
    # Output
    if args.append:
        # Load existing agents
        append_path = Path(args.append)
        if append_path.exists():
            with open(append_path, 'r') as f:
                agents = json.load(f)
        else:
            agents = []
        
        # Check for duplicate agent_id
        existing_ids = {a["agent_id"] for a in agents}
        if agent["agent_id"] in existing_ids:
            print(f"Warning: agent_id '{agent['agent_id']}' already exists. Skipping append.")
            return 1
        
        agents.append(agent)
        
        with open(append_path, 'w') as f:
            json.dump(agents, f, indent=2)
        
        print(f"Agent appended to {append_path}")
    elif args.output:
        with open(args.output, 'w') as f:
            json.dump(agent, f, indent=2)
        print(f"Agent written to {args.output}")
    else:
        print(json.dumps(agent, indent=2))
    
    # Show report
    if args.report or not args.output:
        print("\n" + "="*60)
        print("TRANSFORMATION REPORT")
        print("="*60)
        print(transformer.get_report())
    
    return 0


def main():
    """Main function - no longer needs asyncio since db load is synchronous."""
    import asyncio
    return asyncio.run(async_main())


if __name__ == "__main__":
    exit(main())
