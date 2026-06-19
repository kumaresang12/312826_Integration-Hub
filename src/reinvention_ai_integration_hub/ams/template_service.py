"""
MethodOneTemplateService
========================

Fetches pre-built journey templates for ITSM mode requests.

**Current behaviour (hardcoded phase)**:
    Always returns ``ams_templates/ams_journey_template.json`` when
    ``skill == "itsm_engineering"``.  Returns ``None`` for every other skill,
    which causes ``JourneyBuilderService`` to fall back to the normal LLM flow.

**Future (Method One API)**:
    Replace the body of ``fetch_template()`` with an HTTP call to the Method
    One API.  Return ``None`` on any error *or* when the API returns no
    matching template — the LLM fallback is then triggered automatically.
    No other files need to change.
"""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Resolve template path relative to this file so it works regardless of cwd.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_AMS_TEMPLATE_PATH = _REPO_ROOT / "ams_templates" / "ams_journey_template.json"


class MethodOneTemplateService:
    """
    Resolves pre-built journey templates for ITSM mode requests.

    The template is loaded once from disk and cached in-process.  A missing
    or unreadable file is treated as "no template" (``None`` return), which
    triggers the existing LLM plan generation path — no hard failure.
    """

    def __init__(self) -> None:
        self._ams_template: dict | None = None
        self._ams_template_loaded: bool = False  # sentinel: distinguish "not loaded" from "loaded but None"

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_ams_template(self) -> dict | None:
        """Load ``ams_journey_template.json`` once and cache the result."""
        if self._ams_template_loaded:
            return self._ams_template

        self._ams_template_loaded = True
        try:
            with open(_AMS_TEMPLATE_PATH, encoding="utf-8") as fh:
                self._ams_template = json.load(fh)
            logger.info(
                "[TEMPLATE_SERVICE] AMS template loaded from %s",
                _AMS_TEMPLATE_PATH,
            )
        except FileNotFoundError:
            logger.warning(
                "[TEMPLATE_SERVICE] AMS template not found at %s — LLM fallback will be used",
                _AMS_TEMPLATE_PATH,
            )
        except Exception as exc:
            logger.warning(
                "[TEMPLATE_SERVICE] Failed to load AMS template: %s — LLM fallback will be used",
                exc,
            )

        return self._ams_template

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def fetch_template(
        self,
        query: str,       # noqa: ARG002  (unused until Method One API is wired)
        tenant_id: str,   # noqa: ARG002  (unused until Method One API is wired)
        skill: str,
    ) -> dict | None:
        """Return a pre-built journey template for the given skill.

        Parameters
        ----------
        query:
            The user's request text.  Unused in the hardcoded phase; will
            be forwarded to the Method One API when that integration lands.
        tenant_id:
            Tenant identifier.  Unused in the hardcoded phase.
        skill:
            The active skill name (e.g. ``"itsm_engineering"``).

        Returns
        -------
        dict | None
            Full template dict if a match is found, ``None`` otherwise.
            A ``None`` return triggers the LLM plan-generation fallback in
            ``JourneyBuilderService``.
        """
        if skill != "itsm_engineering":
            logger.debug(
                "[TEMPLATE_SERVICE] skill=%s — no template for this skill, using LLM flow",
                skill,
            )
            return None
        #TODO call method one to fetch template based on query and tenant_id, for now we are hardcoding the template for itsm_engineering skill
        template = self._load_ams_template()
        if template is None:
            logger.warning(
                "[TEMPLATE_SERVICE] AMS template unavailable — falling back to LLM flow"
            )
        return template
