"""
Intent Classification Schemas — S2 (M1)

The LLM classifier reads a user message and returns one of:
  - M1Schema   → enterprise consulting / transformation journey  (S2)
  - None       → out of domain

Design principles:
  - `intent` is the only hard-required field — the routing decision.
  - All other fields are Optional. The LLM fills what it can extract from the
    user's message; the rest stays None.
  - None on a blocking field triggers a targeted clarifying question, one per
    turn, until the schema is complete enough to hand off to the planner.
  - `ask_mode` is NOT in this schema — it is a frontend toggle on
    ChatCompletionRequest (like Cursor's Ask/Agent switch).

Capability matching (S2 gate) is handled by the scope classifier (scope_router.py).
The scope session locks to S2 before any planning handler is invoked.
M1Schema.matched_capabilities is the LLM's classification output used to enrich
the Enterprise Memory search query in M1PlanningHandler.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────────────────
# S2 — M1 (Method1 / Enterprise Consulting / Transformation)
# ─────────────────────────────────────────────────────────────────────────────


class M1Capability(str, Enum):
    """All 27 Method1 capabilities verbatim from context_builder_config.json."""

    ONGOING_SUPPORT_MAINTENANCE           = "Ongoing support and maintenance for enterprise applications"
    CLOUD_INFRASTRUCTURE_MANAGEMENT       = "Cloud infrastructure management and monitoring"
    OUTSOURCE_IT_OPERATIONS               = "Outsource IT operations including incident management and ITIL"
    UNIFIED_MANAGED_SERVICES              = "Unified managed services covering applications, infrastructure, and operations"
    APP_MIGRATION_LIFT_AND_SHIFT          = "Application migration to cloud as-is lift and shift"
    APP_MIGRATION_CLOUD_OPTIMISATION      = "Application migration with cloud optimization and replatforming"
    DATA_WAREHOUSE_MIGRATION              = "Data warehouse and database migration to cloud"
    DATA_PLATFORM_MIGRATION_CLOUD_NATIVE  = "Data platform migration with cloud-native refactoring"
    MODERN_CLOUD_NATIVE_DATA_PLATFORM     = "Modern cloud-native data platform and data lake implementation"
    CUSTOM_SOFTWARE_DEV_WATERFALL         = "Custom software development with waterfall methodology"
    CUSTOM_SOFTWARE_DEV_AGILE             = "Custom software development with agile methodology"
    SAP_S4HANA_ERP                        = "SAP S/4HANA ERP implementation"
    SALESFORCE_CRM                        = "Salesforce CRM implementation and value transformation"
    ORACLE_FUSION_ERP_HCM                 = "Oracle Fusion Cloud ERP and HCM implementation"
    DYNAMICS_365_ERP                      = "Dynamics 365 ERP implementation"
    THREAT_EXPOSURE_MANAGEMENT            = "Continuous threat exposure management and security assessment"
    IDENTITY_GOVERNANCE_ACCESS_MGMT       = "Identity governance and access management implementation"
    INFRASTRUCTURE_VULNERABILITY_SCANNING = "Infrastructure vulnerability scanning and remediation"
    GENERATIVE_AI_AGENTS_ENTERPRISE       = "Generative AI agents for enterprise automation"
    RESPONSIBLE_AI_FRAMEWORK              = "Responsible AI framework with governance and ethics"
    ECOMMERCE_PLATFORM                    = "eCommerce platform implementation"
    MANUFACTURING_EXECUTION_SYSTEM        = "Manufacturing execution system digitization"
    PRODUCT_LIFECYCLE_MANAGEMENT          = "Product lifecycle management platform transformation"
    TRANSFORMATION_STRATEGY_ROADMAP       = "Transformation strategy with integrated roadmap"
    OPERATING_MODEL_EVOLUTION             = "Organizational operating model evolution and reinvention"
    COST_OPTIMISATION_PRODUCTIVITY        = "Cost optimization and productivity improvement through technology"
    IT_OPERATIONS_MODERNISATION           = "IT operations modernization and reinvention"


class M1Schema(BaseModel):
    """
    S2 — Method1 intent schema.

    Matched when the user message is about enterprise consulting, transformation,
    cloud migration (infrastructure level), ERP, managed services, security, or AI strategy.

    matched_capabilities is used by M1PlanningHandler to enrich the Enterprise
    Memory search query. All other fields enrich plan descriptions.
    None on any field is acceptable — M1 never blocks on missing context.
    """

    intent: Literal["M1"]

    matched_capabilities: list[M1Capability] = Field(default_factory=list)
    industry: str | None = None          # e.g. "Healthcare", "Retail", "Finance"
    technology: str | None = None        # e.g. "SAP S/4HANA", "Azure", "Salesforce"
    current_state: str | None = None     # e.g. "on-prem Oracle ERP"
    desired_outcome: str | None = None   # e.g. "move to SAP on Azure"
    methodology: Literal["agile", "waterfall"] | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Top-level classifier output
#
#   M1Schema   → route to Method1 / enterprise consulting pipeline
#   None       → out of domain — return boundary message, no pipeline invoked
# ─────────────────────────────────────────────────────────────────────────────

IntentSchema = M1Schema | None
