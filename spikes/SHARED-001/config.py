"""
Configuration for Multi-Region Data Residency Pattern spike.
"""
import os
from dotenv import load_dotenv
from typing import Dict

load_dotenv()

# API service port
API_PORT = int(os.getenv("API_PORT", "8000"))
API_URL = os.getenv("API_URL", f"http://localhost:{API_PORT}")

# Supported regions
REGIONS = ["eu-west-1", "us-east-1", "ap-south-1"]  # EU, US, Asia

# Tenant to region mapping (mock - in production, this would be in a database)
# Format: {tenant_id: region}
TENANT_REGION_MAPPING: Dict[str, str] = {
    "acme-corp": "eu-west-1",      # German company → EU
    "us-corp": "us-east-1",         # US company → US
    "india-tech": "ap-south-1",    # Indian company → Asia
    "eu-tenant": "eu-west-1",       # Another EU tenant
    "us-tenant": "us-east-1",       # Another US tenant
}

# Global metadata store configuration
GLOBAL_METADATA_ENABLED = os.getenv("GLOBAL_METADATA_ENABLED", "true").lower() == "true"

# Region enforcement (strict mode - blocks all cross-region access)
STRICT_REGION_ENFORCEMENT = os.getenv("STRICT_REGION_ENFORCEMENT", "true").lower() == "true"

# Logging
ENABLE_LOGGING = os.getenv("ENABLE_LOGGING", "true").lower() == "true"
LOG_FILE = os.getenv("LOG_FILE", "region_access.log")
