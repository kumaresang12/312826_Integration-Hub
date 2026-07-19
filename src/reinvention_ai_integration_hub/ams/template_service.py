"""
MethodOneTemplateService
========================

Fetches pre-built journey templates for ITSM mode requests from the
Template Search API.

**Phase 1 (current)**: Upstream dev-tunnel endpoint configured via
``TEMPLATE_SEARCH_BASE_URL`` + ``TEMPLATE_SEARCH_PATH``.

**Phase 2 (future)**: Point the same env vars at the Enterprise Memory
endpoint and enable EM auth headers via ``TEMPLATE_SEARCH_AUTH_MODE=em``.

Any error, empty result, or malformed response returns ``None`` so
``JourneyBuilderService`` falls back to the normal LLM plan-generation flow.
"""

import logging
import os

import aiohttp
from auth.keycloak import resolve_em_token

logger = logging.getLogger(__name__)


class MethodOneTemplateService:
    """
    Resolves pre-built journey templates for ITSM mode requests by calling
    the Template Search API.  Returns ``None`` on any failure to trigger the
    existing LLM plan-generation fallback in ``JourneyBuilderService``.
    """

    def __init__(self) -> None:
        self._base_url = os.getenv(
            "TEMPLATE_SEARCH_BASE_URL",
            "https://dev01.riai-le.accenture.com/riai/enterprise-memory-cognee",
        ).rstrip("/")
        self._path = os.getenv("TEMPLATE_SEARCH_PATH", "/api/v1/templates/search")
        self._top_k = int(os.getenv("TEMPLATE_SEARCH_TOP_K", "5"))
        self._timeout = int(os.getenv("TEMPLATE_SEARCH_TIMEOUT", "30"))
        self._include_llm_response = (
            os.getenv("TEMPLATE_SEARCH_INCLUDE_LLM_RESPONSE", "false").lower() == "true"
        )

    async def fetch_template(
        self,
        query: str,
        tenant_id: str,
        skill: str,
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        trace_id: str | None = None,
    ) -> dict | None:
        """Return a pre-built journey template for the given skill.

        Parameters
        ----------
        query:
            The user's request text — forwarded to the Template Search API.
        tenant_id:
            Tenant identifier. Reserved for Phase 2 (Enterprise Memory
            ``tenant-id`` header).
        skill:
            The active skill name (e.g. ``"itsm_engineering"``).
        transaction_id:
            Upstream transaction ID for audit/tracing.
        product_caller:
            Product caller identifier for audit.
        trace_id:
            Distributed trace ID for observability.

        Returns
        -------
        dict | None
            Template dict (matching ``ams_journey_template.json`` shape) if a
            match is found, ``None`` otherwise. A ``None`` return triggers
            the LLM plan-generation fallback in ``JourneyBuilderService``.
        """
        if skill != "itsm_engineering":
            logger.debug(
                "[TEMPLATE_SERVICE] skill=%s — no template for this skill, using LLM flow",
                skill,
            )
            return None
        if not query:
            logger.info(
                "[TEMPLATE_SERVICE] empty query — falling back to LLM flow"
            )
            return None

        url = f"{self._base_url}{self._path}"
        body = {
            "query": query,
            "top_k": self._top_k,
            "include_llm_response": self._include_llm_response,
        }

        from utils.validation import sanitize_product_caller, sanitize_trace_id, sanitize_transaction_id

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-transactionId": sanitize_transaction_id(transaction_id, logger=logger),
            "x-productCaller": sanitize_product_caller(product_caller, logger=logger),
            "trace-id": sanitize_trace_id(trace_id, logger=logger),
        }
        em_token = resolve_em_token(subject_token)
        if em_token:
            headers["authorization"] = f"Bearer {em_token}"
        logger.debug(
            "[TEMPLATE_SERVICE] fetching template — tenant_id=%s, url=%s, top_k=%d, trace_id=%s",
            tenant_id,
            url,
            self._top_k,
            headers.get("trace-id"),
        )

        try:
            timeout = aiohttp.ClientTimeout(total=self._timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(url, json=body, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning(
                            "[TEMPLATE_SERVICE] status=%s from %s — LLM fallback",
                            resp.status,
                            url,
                        )
                        return None
                    payload = await resp.json()
                    logger.info("[TEMPLATE_SERVICE] API response received — status=%s, response=%s", resp.status, str(payload)[:100])
        except Exception as exc:
            logger.warning(
                "[TEMPLATE_SERVICE] fetch failed (%s) — LLM fallback", exc
            )
            return None

        template_json = self._extract_template_json(payload)
        if template_json is None:
            logger.info(
                "[TEMPLATE_SERVICE] no usable template in response — LLM fallback"
            )
            return None

        execution_payload = template_json.get("execution_payload", {})
        steps = execution_payload.get("matches") or execution_payload.get("phases", [])

        logger.info(
            "[TEMPLATE_SERVICE] template fetched — name=%s, Steps=%d",
            template_json.get("template_name"),
            len(steps),
        )
        return template_json

    @staticmethod
    def _extract_template_json(payload: dict) -> dict | None:
        """Extract ``template_json`` from the Template Search API response.

        Handles both possible shapes:
            - ``results``: list of hits — pick the first (highest score)
            - ``results``: single dict — use directly
        Returns ``None`` if the shape is unrecognised or ``execution_payload``
        is missing (which the streamer requires).
        """
        if not isinstance(payload, dict):
            return None

        results = payload.get("results")
        if not results:
            return None

        first = results[0] if isinstance(results, list) else results
        if not isinstance(first, dict):
            return None

        template_json = first.get("template_json")
        if not isinstance(template_json, dict):
            return None
        if "execution_payload" not in template_json:
            return None
        
        return template_json
