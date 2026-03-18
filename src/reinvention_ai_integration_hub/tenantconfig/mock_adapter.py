"""
Mock Config Adapter
Reads tenant configuration and agent registry from local JSON files
instead of connecting to PostgreSQL. Activated via MOCK_CONFIG=true env var.

Usage:
    1. Start server with VPN to get real DB config printed on startup
    2. Copy the printed config into tests/mock_config/mock_tenant_configs.json and tests/mock_config/mock_agents.json
    3. Set MOCK_CONFIG=true in .env
    4. Disconnect VPN and restart server - it will use local JSON files
"""

import json
import logging
import os
from pathlib import Path
from typing import Optional, List

from tenantconfig.adapter import DatabaseAdapter
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# Default mock config directory relative to project root
_PROJECT_ROOT = Path(__file__).resolve().parents[3]  # tenantconfig -> reinvention_ai_integration_hub -> src -> project root
_DEFAULT_MOCK_DIR = _PROJECT_ROOT / "tests" / "mock_config"


class MockConfigAdapter(DatabaseAdapter):
    """
    Mock implementation of DatabaseAdapter that reads from local JSON files.
    
    Looks for:
        - tests/mock_config/mock_tenant_configs.json  (tenant configurations)
        - tests/mock_config/mock_agents.json          (agent registries)
    
    These files should mirror the exact structure returned by the cloud PostgreSQL DB.
    """
    
    def __init__(self):
        """Initialize Mock Config adapter"""
        self.mock_dir = Path(os.getenv("MOCK_CONFIG_DIR", str(_DEFAULT_MOCK_DIR)))
        self.tenant_configs_file = self.mock_dir / "mock_tenant_configs.json"
        self.agents_file = self.mock_dir / "mock_agents.json"
        
        logger.info(f"MockConfigAdapter initialized")
        logger.info(f"  Tenant configs file: {self.tenant_configs_file}")
        logger.info(f"  Agent registry file: {self.agents_file}")
        
        if not self.tenant_configs_file.exists():
            logger.warning(
                f"Mock tenant configs file not found: {self.tenant_configs_file}. "
                f"Start with VPN first to capture real config, then paste into this file."
            )
        if not self.agents_file.exists():
            logger.warning(
                f"Mock agents file not found: {self.agents_file}. "
                f"Start with VPN first to capture real config, then paste into this file."
            )
    
    def _load_tenant_configs(self) -> List[dict]:
        """Load tenant configs from JSON file"""
        if not self.tenant_configs_file.exists():
            logger.error(f"Mock tenant configs file not found: {self.tenant_configs_file}")
            return []
        
        try:
            with open(self.tenant_configs_file, "r") as f:
                data = json.load(f)
            return data if isinstance(data, list) else [data]
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading mock tenant configs: {e}")
            return []
    
    def _load_agents(self) -> List[dict]:
        """Load agent registries from JSON file"""
        if not self.agents_file.exists():
            logger.error(f"Mock agents file not found: {self.agents_file}")
            return []
        
        try:
            with open(self.agents_file, "r") as f:
                data = json.load(f)
            return data if isinstance(data, list) else [data]
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading mock agents: {e}")
            return []
    
    def get_tenant_config(self, tenant_id: str) -> Optional[TenantConfig]:
        """
        Get tenant configuration from mock JSON file
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            TenantConfig if found, None otherwise
        """
        configs = self._load_tenant_configs()
        for config_data in configs:
            if config_data.get("tenant_id") == tenant_id:
                try:
                    tenant_config = TenantConfig(**config_data)
                    logger.info(f"Retrieved tenant config from mock: {tenant_id}")
                    return tenant_config
                except Exception as e:
                    logger.error(f"Error parsing mock tenant config for {tenant_id}: {e}")
                    return None
        
        logger.warning(f"Tenant configuration not found in mock data: {tenant_id}")
        return None
    
    def get_all_tenant_configs(self) -> List[TenantConfig]:
        """
        Get all tenant configurations from mock JSON file
        
        Returns:
            List of TenantConfig objects
        """
        configs = self._load_tenant_configs()
        result = []
        for config_data in configs:
            try:
                result.append(TenantConfig(**config_data))
            except Exception as e:
                logger.error(f"Error parsing mock tenant config: {e}")
        
        logger.info(f"Retrieved {len(result)} tenant configs from mock")
        return result
    
    def get_all_agent_registries(self) -> List[dict]:
        """
        Get all agent registries from mock JSON file
        
        Returns:
            List of agent registry dicts
        """
        agents = self._load_agents()
        logger.info(f"Retrieved {len(agents)} agent registries from mock")
        return agents
    
    def create_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Create tenant configuration (updates mock JSON file)
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        try:
            configs = self._load_tenant_configs()
            configs.append(tenant_config.model_dump())
            
            with open(self.tenant_configs_file, "w") as f:
                json.dump(configs, f, indent=2, default=str)
            
            logger.info(f"Created tenant config in mock: {tenant_config.tenant_id}")
            return True
        except Exception as e:
            logger.error(f"Error writing mock tenant config: {e}")
            return False
    
    def update_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Update tenant configuration (updates mock JSON file)
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        try:
            configs = self._load_tenant_configs()
            updated = False
            for i, config_data in enumerate(configs):
                if config_data.get("tenant_id") == tenant_config.tenant_id:
                    configs[i] = tenant_config.model_dump()
                    updated = True
                    break
            
            if not updated:
                logger.warning(f"Tenant not found for update in mock: {tenant_config.tenant_id}")
                return False
            
            with open(self.tenant_configs_file, "w") as f:
                json.dump(configs, f, indent=2, default=str)
            
            logger.info(f"Updated tenant config in mock: {tenant_config.tenant_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating mock tenant config: {e}")
            return False
    
    def close(self):
        """No-op for mock adapter"""
        logger.info("MockConfigAdapter closed (no-op)")
