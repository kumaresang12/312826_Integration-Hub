"""
Repository for tenant configuration
Uses adapter pattern for database operations (AWS RDS PostgreSQL)
"""

import json
import os
from typing import Optional
import logging
from pathlib import Path

from tenantconfig.factory import get_database_adapter
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class TenantConfigRepository:
    """Repository for tenant configuration operations using adapter pattern"""
    
    def __init__(self, adapter_type: Optional[str] = None):
        """Initialize repository with database adapter factory"""
        self.adapter = get_database_adapter(adapter_type)
        logger.info(f"TenantConfigRepository initialized with adapter: {type(self.adapter).__name__}")

    def _get_exclusion_overrides_for_tenant(self, tenant_id: str) -> Optional[dict]:
        """
        Read tenant-specific exclusion overrides from local JSON file.

        This provides a backend-only override path when runtime tenant config is
        sourced from DB and DB schema cannot be changed.
        """
        if os.getenv("TENANT_EXCLUSION_OVERRIDES_ENABLED", "true").lower().strip() != "true":
            return None

        project_root = Path(__file__).resolve().parents[3]
        override_file = Path(
            os.getenv(
                "TENANT_EXCLUSION_OVERRIDES_FILE",
                str(project_root / "config" / "sample_tenant_configs.json"),
            )
        )

        if not override_file.exists():
            return None

        try:
            with open(override_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            logger.warning(
                f"Failed to read tenant exclusion overrides from {override_file}: {str(e)}"
            )
            return None

        configs = data if isinstance(data, list) else [data]
        for config in configs:
            if config.get("tenant_id") == tenant_id:
                return {
                    "excluded_agent_ids": config.get("excluded_agent_ids"),
                    "excluded_agent_names": config.get("excluded_agent_names"),
                }
        return None

    def _apply_exclusion_overrides(self, tenant_config: TenantConfig) -> TenantConfig:
        """Overlay tenant exclusion lists from local file on top of DB config."""
        overrides = self._get_exclusion_overrides_for_tenant(tenant_config.tenant_id)
        if not overrides:
            return tenant_config

        excluded_agent_ids = overrides.get("excluded_agent_ids")
        excluded_agent_names = overrides.get("excluded_agent_names")

        if isinstance(excluded_agent_ids, list):
            tenant_config.excluded_agent_ids = [str(v).strip() for v in excluded_agent_ids if str(v).strip()]

        if isinstance(excluded_agent_names, list):
            tenant_config.excluded_agent_names = [str(v).strip() for v in excluded_agent_names if str(v).strip()]

        if tenant_config.excluded_agent_ids or tenant_config.excluded_agent_names:
            logger.info(
                "Applied tenant exclusion overrides for %s: ids=%d names=%d",
                tenant_config.tenant_id,
                len(tenant_config.excluded_agent_ids),
                len(tenant_config.excluded_agent_names),
            )

        return tenant_config
    
    def get_tenant_config(self, tenant_id: str) -> Optional[TenantConfig]:
        """
        Get tenant configuration by tenant ID from AWS RDS PostgreSQL
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            TenantConfig if found, None otherwise
        """
        tenant_config = self.adapter.get_tenant_config(tenant_id)
        if not tenant_config:
            return None
        return self._apply_exclusion_overrides(tenant_config)
    
    def create_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Create tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        return self.adapter.create_tenant_config(tenant_config)
    
    def update_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Update tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        return self.adapter.update_tenant_config(tenant_config)
    
    def get_all_tenant_ids(self) -> list[str]:
        """
        Get all tenant IDs from AWS RDS PostgreSQL
        
        Returns:
            List of tenant ID strings
        """
        return self.adapter.get_all_tenant_ids()
