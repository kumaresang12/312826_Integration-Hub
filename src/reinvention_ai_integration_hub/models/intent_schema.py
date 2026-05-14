"""
Intent Classification Schemas — S2 (M1) and S3 (GWP)

The LLM classifier reads a user message and returns one of:
  - M1Schema   → enterprise consulting / transformation journey  (S2)
  - GWPSchema  → code generation: greenfield / enhancement / migration  (S3)
  - None       → out of domain

Design principles:
  - `intent` is the only hard-required field — the routing decision.
  - All other fields are Optional. The LLM fills what it can extract from the
    user's message; the rest stays None.
  - None on a blocking field triggers a targeted clarifying question, one per
    turn, until the schema is complete enough to hand off to the planner.
  - `ask_mode` is NOT in this schema — it is a frontend toggle on
    ChatCompletionRequest (like Cursor's Ask/Agent switch).

Capability matching (S2/S3 gate) is already handled by:
  context_builder_service._matches_method1_capabilities()
  context_builder_service._matches_gen_wizard_proxy_capabilities()
Those run before routing and use the tenant config capability lists directly.
M1Schema.matched_capabilities is separate — it is the LLM's classification
output used to enrich the Enterprise Memory search query in M1PlanningHandler.
GWP detail models have no matched_capabilities; routing is already done.

codebase_location values (enhancement / migration only):
  GitHub URL    → Gate 3 auto-clones the repo
  "file_upload" → files already attached to the request
  "local"       → show inline folder picker (frontend resolves)
  None          → ask: "Is your code on GitHub or your local machine?"
                      ↳ GitHub → ask for the URL
                      ↳ Local  → set "local" → show folder picker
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
# S3 — GWP (GenWizardProxy / Code Generation)
# Three sub-types: greenfield | enhancement | migration
# ─────────────────────────────────────────────────────────────────────────────


class GreenFieldDetail(BaseModel):
    """
    Brand new application built from scratch.

    Blocking field: what_to_build
      If None → ask: "What would you like to build?"

    No codebase needed — Gate 3 workspace resolution is skipped for greenfield.
    """

    task_type: Literal["greenfield"]

    what_to_build: str | None = None         # e.g. "task manager with add/edit/delete/filter"
    target_language: str | None = None       # e.g. "Python", "TypeScript"
    target_framework: str | None = None      # e.g. "FastAPI", "Next.js"
    project_name: str | None = None
    deployment_target: str | None = None     # e.g. "Docker", "Kubernetes", "AWS Lambda"
    additional_requirements: str | None = None

    def first_missing_blocking_field(self) -> str | None:
        """Return the question to ask if a blocking field is missing, else None.

        Called by the service layer each turn. Returns the first unanswered
        blocking question so the backend can ask it. None means ready to plan.
        """
        if not self.what_to_build:
            return "What would you like to build? Please describe the application and its key features."
        return None


class EnhancementDetail(BaseModel):
    """
    Enhancing, fixing, or extending an existing codebase in-place.

    Blocking fields (checked in order):
      feature_description  → ask: "What changes do you need made to the codebase?"
      codebase_location    → ask: "Is your code on GitHub or your local machine?"
                                 ↳ GitHub  → ask for URL → set codebase_location
                                 ↳ Local   → set "local" → show folder picker
    """

    task_type: Literal["enhancement"]

    feature_description: str | None = None   # e.g. "Add OAuth2 login to the existing service"
    codebase_location: str | None = None     # GitHub URL / "file_upload" / "local" / None
    existing_language: str | None = None     # e.g. "Java", "COBOL"
    existing_framework: str | None = None    # e.g. "Spring Boot", "Django"
    what_to_change: str | None = None        # short label e.g. "user-registration"
    change_type: Literal["feature", "bug_fix", "refactor", "optimise", "containerise", "integrate"] | None = None
    project_name: str | None = None
    deployment_target: str | None = None
    additional_requirements: str | None = None

    def first_missing_blocking_field(self) -> str | None:
        """Return the question to ask if a blocking field is missing, else None.

        Called by the service layer each turn. Returns the first unanswered
        blocking question so the backend can ask it. None means ready to plan.
        """
        if not self.feature_description:
            return "What changes do you need made to the codebase? Please describe the feature, bug fix, or improvement in detail."
        if not self.codebase_location:
            return "Is your codebase on GitHub or on your local machine?"
        return None


class MigrationDetail(BaseModel):
    """
    Moving an existing codebase to a new language, framework, or platform.

    Blocking fields (checked in order):
      target_language      → ask: "What language/framework should we migrate to?"
      codebase_location    → ask: "Is your code on GitHub or your local machine?"
                                 ↳ GitHub  → ask for URL → set codebase_location
                                 ↳ Local   → set "local" → show folder picker
    """

    task_type: Literal["migration"]

    target_language: str | None = None       # e.g. "Python", "TypeScript"
    codebase_location: str | None = None     # GitHub URL / "file_upload" / "local" / None
    source_language: str | None = None       # e.g. "COBOL", "Java" — inferred from code if absent
    source_framework: str | None = None      # e.g. "Spring Boot", "AngularJS"
    target_framework: str | None = None      # e.g. "FastAPI", "React"
    migration_scope: str | None = None       # e.g. "full rewrite", "API layer only"
    project_name: str | None = None
    deployment_target: str | None = None
    additional_requirements: str | None = None

    def first_missing_blocking_field(self) -> str | None:
        """Return the question to ask if a blocking field is missing, else None.

        Called by the service layer each turn. Returns the first unanswered
        blocking question so the backend can ask it. None means ready to plan.
        """
        if not self.target_language:
            return "What language and framework should we migrate the codebase to?"
        if not self.codebase_location:
            return "Is your codebase on GitHub or on your local machine?"
        return None


class GWPSchema(BaseModel):
    """
    S3 — GenWizardProxy intent schema.

    Matched when the user message is about writing, migrating, or enhancing code.

    task_type and detail are both None when the user's intent is ambiguous
    (e.g. "help me with my Python project"). The backend asks one clarifying
    question per turn until task_type is determined, then fills detail fields.
    """

    intent: Literal["GWP"]

    task_type: Literal["greenfield", "enhancement", "migration"] | None = None
    detail: GreenFieldDetail | EnhancementDetail | MigrationDetail | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Top-level classifier output
#
#   M1Schema   → route to Method1 / enterprise consulting pipeline
#   GWPSchema  → route to GenWizardProxy / code generation pipeline
#   None       → out of domain — return boundary message, no pipeline invoked
# ─────────────────────────────────────────────────────────────────────────────

IntentSchema = M1Schema | GWPSchema | None
