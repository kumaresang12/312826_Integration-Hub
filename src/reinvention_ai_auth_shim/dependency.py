"""
FastAPI security dependency for Integration Hub.

Validates the incoming Bearer token (issued by canvas-web-core) using
``validate_token()`` from the Keycloak module, runs the role-based decision
check, and returns a ``TokenClaims`` object that endpoint handlers can consume.

Usage in an endpoint::

    from auth import TokenClaims, get_token_claims

    @app.post("/v1/chat/completions")
    async def chat_completions(
        token_claims: TokenClaims = Depends(get_token_claims),
        ...
    ):
        user_id  = token_claims.user_id
        realm_id = token_claims.realm_id
        # Pass token_str downstream for OBO token exchange:
        subject_token = token_claims.token_str
"""

import logging
from importlib import import_module
from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from models.chat_completion import ChatCompletionRequest, ChatMessage, ConversationSummary
from repositories.tenant_config_repository import TenantConfigRepository
from services.journey_builder_service import JourneyBuilderService
from utils.control_team_event_emitter import emit_http_error_event

from .keycloak import (
    KEYCLOAK_ENABLED,
    check_decision,
    validate_token,
)

logger = logging.getLogger(__name__)

# Shared HTTPBearer scheme — FastAPI infers the OpenAPI security requirement from
# this, so all endpoints that Depend on get_token_claims show the Authorize button.
_bearer = HTTPBearer(auto_error=False)
_tenant_repo = TenantConfigRepository()
_journey_builder_service: JourneyBuilderService | None = None


def _get_journey_builder_service() -> JourneyBuilderService:
    """Lazily initialize JourneyBuilderService for intent classification reuse."""
    global _journey_builder_service
    if _journey_builder_service is None:
        _journey_builder_service = JourneyBuilderService()
    return _journey_builder_service


@dataclass
class TokenClaims:
    """Verified JWT claims extracted from the incoming Bearer token.

    Attributes:
        realm_id:  Keycloak realm name resolved from the JWT issuer (e.g. ``eng-sandbox1``).
        user_id:   Subject identifier (``sub`` claim).
        token_str: Raw JWT string — kept for downstream OBO token exchange calls.
        raw:       Full decoded JWT payload for advanced use cases.
    """

    realm_id: str
    user_id: str
    token_str: str
    raw: dict = field(repr=False)


def _extract_realm(payload: dict) -> str:
    """Resolve the Keycloak realm name from JWT payload.

    Priority order:
    1. ``realm`` claim (explicit)
    2. ``tid`` claim
    3. Parse realm name from the issuer URL: ``.../realms/<realm>``
    """
    issuer: str = payload.get("iss", "")
    realm = (
        payload.get("realm")
        or payload.get("tid")
        or (issuer.rstrip("/").split("/realms/")[-1] if "/realms/" in issuer else None)
    )
    return str(realm).strip() if realm else ""


def _load_hub_emitter_modules() -> list[object]:
    """Load all known emitter module aliases so context is seeded in each instance."""
    modules: list[object] = []
    for module_name in (
        "utils.control_team_event_emitter",
        "reinvention_ai_integration_hub.utils.control_team_event_emitter",
    ):
        try:
            modules.append(import_module(module_name))
        except Exception:
            continue
    return modules


def _seed_hub_event_context(*, token: str, request: Request) -> None:
    """Seed request-scoped hub event context so downstream emitters inherit JWT token."""
    try:
        modules = _load_hub_emitter_modules()
        if not modules:
            raise RuntimeError("No control_team_event_emitter module could be imported")

        trace_id = (
            request.headers.get("trace_id")
            or request.headers.get("trace-id")
            or request.headers.get("x-trace-id")
        )

        for module in modules:
            module.set_event_trace_id(trace_id)
            module.set_event_jwt_token(token)
            module.remember_event_jwt_context(jwt_token=token, trace_id=trace_id)
    except Exception:
        logger.warning("[AUTH] Hub event context seeding failed", exc_info=True)


async def get_token_claims(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> TokenClaims:
    """FastAPI dependency — validates the Bearer token and returns verified claims.

    When ``KEYCLOAK_ENABLED`` is ``false`` (env var), auth is bypassed and a
    dummy ``TokenClaims`` is returned for local development.

    Steps:
    1. Extract the raw token string from the ``Authorization: Bearer`` header.
    2. Call ``validate_token()`` to verify signature, audience, issuer, and expiry.
    3. Resolve ``realm_id`` and ``user_id`` from the decoded claims.
    4. Call ``check_decision()`` for the role-based policy gate.
    5. Return ``TokenClaims`` including the raw ``token_str`` for OBO exchange.

    Raises:
        HTTPException 401: Missing, malformed, expired, wrong-audience, or invalid JWT.
        HTTPException 403: Role check denies the request.
        HTTPException 400: ``realm_id`` or ``user_id`` cannot be resolved from claims.
    """
    existing_claims = getattr(request.state, "token_claims", None)
    if isinstance(existing_claims, TokenClaims):
        return existing_claims

    if not KEYCLOAK_ENABLED:
        logger.warning(
            "[AUTH] Keycloak authentication is DISABLED (KEYCLOAK_ENABLED=false). "
            "Do NOT use this in production."
        )
        return TokenClaims(
            realm_id="local",
            user_id="local-dev-user",
            token_str="",
            raw={},
        )

    if credentials is None or not credentials.credentials.strip():
        request.state.hub_error_emitted = True
        emit_http_error_event(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_name="MissingBearerToken",
            error_message="Missing Bearer token",
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()
    token_hint = token[:20] + "..." if len(token) > 20 else token
    logger.info(
        "==> [AUTH] JWT authentication flow started (token hint: %s)", token_hint
    )

    # --- Step 1/4: Validate JWT signature, audience, issuer and expiry ---
    logger.debug("  [1/4] Verifying JWT via Keycloak JWKS...")
    try:
        payload = validate_token(token)
    except ValueError as exc:
        logger.warning(
            "  [1/4] FAILED — Token validation error (hint: %s): %s", token_hint, exc
        )
        request.state.hub_error_emitted = True
        _seed_hub_event_context(token=token, request=request)
        emit_http_error_event(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_name=exc.__class__.__name__,
            error_message=str(exc),
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    logger.debug(
        "  [1/4] Token valid — sub: %s, azp: %s", payload.get("sub"), payload.get("azp")
    )

    # --- Step 2/4: Extract realm and user identity ---
    logger.debug("  [2/4] Extracting realm and user identity...")
    realm_id = _extract_realm(payload)
    user_id = payload.get("sub") or payload.get("user_id") or payload.get("uid") or ""

    if not realm_id:
        logger.error(
            "realm_id could not be resolved from token claims — sub: %s, iss: %s",
            payload.get("sub"),
            payload.get("iss"),
        )
        request.state.hub_error_emitted = True
        _seed_hub_event_context(token=token, request=request)
        emit_http_error_event(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_name="MissingRealmId",
            error_message="realm_id could not be resolved from token claims",
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="realm_id could not be resolved from token claims",
        )

    if not user_id:
        logger.error("user_id (sub) missing from token — iss: %s", payload.get("iss"))
        request.state.hub_error_emitted = True
        _seed_hub_event_context(token=token, request=request)
        emit_http_error_event(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_name="MissingUserId",
            error_message="user_id (sub) not found in token claims",
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id (sub) not found in token claims",
        )

    logger.debug("  [2/4] Identity resolved — realm: %s, user: %s", realm_id, user_id)

    decision_mode = await _resolve_decision_mode(request)

    # --- Step 3/4: Role-based policy gate ---
    logger.debug(
        "  [3/4] Running role-based policy check — sub: %s, resource: integration-hub...",
        user_id,
    )
    logger.info(
        "[AUTH][DECISION_API] Calling decision API: sub=%s realm=%s endpoint=%s method=%s mode=%s resource=integration-hub action=access",
        user_id,
        realm_id,
        request.url.path,
        request.method,
        decision_mode,
    )
    allowed = check_decision(
        payload,
        resource="integration-hub",
        action="access",
        token_str=token,
        endpoint=request.url.path,
        method=request.method,
        mode=decision_mode,
        trace_id=(
            request.headers.get("x-trace-id")
            or request.headers.get("trace-id")
            or request.headers.get("trace_id")
        ),
        request_id=request.headers.get("x-request-id"),
    )
    logger.info(
        "[AUTH][DECISION_API] Decision API result: decision=%s sub=%s realm=%s endpoint=%s method=%s mode=%s",
        "allow" if allowed else "deny",
        user_id,
        realm_id,
        request.url.path,
        request.method,
        decision_mode,
    )
    if not allowed:
        logger.warning(
            "Access denied by role check — sub: %s, realm: %s",
            user_id,
            realm_id,
        )
        request.state.hub_error_emitted = True
        _seed_hub_event_context(token=token, request=request)
        emit_http_error_event(
            status_code=status.HTTP_403_FORBIDDEN,
            error_name="AccessDenied",
            error_message="Access denied: insufficient role",
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: insufficient role",
        )

    # Agent mode ultimately requires execution permissions (journey create).
    # Pre-check that permission here so streaming endpoints return immediate 403
    # instead of failing later after the HTTP stream has already started.
    if (
        request.method.upper() == "POST"
        and request.url.path in {"/v1/chat/completions", "/v1/chat/completions/stream"}
        and decision_mode == "agent"
    ):
        logger.info(
            "[AUTH][DECISION_API] Pre-checking execution access: sub=%s realm=%s endpoint=/v1/journeys method=POST mode=ask",
            user_id,
            realm_id,
        )
        execution_allowed = check_decision(
            payload,
            resource="integration-hub",
            action="access",
            token_str=token,
            endpoint="/v1/journeys",
            method="POST",
            mode="ask",
            trace_id=(
                request.headers.get("x-trace-id")
                or request.headers.get("trace-id")
                or request.headers.get("trace_id")
            ),
            request_id=request.headers.get("x-request-id"),
        )
        logger.info(
            "[AUTH][DECISION_API] Execution pre-check result: decision=%s sub=%s realm=%s",
            "allow" if execution_allowed else "deny",
            user_id,
            realm_id,
        )
        if not execution_allowed:
            logger.warning(
                "Access denied by execution pre-check — sub: %s, realm: %s",
                user_id,
                realm_id,
            )
            request.state.hub_error_emitted = True
            _seed_hub_event_context(token=token, request=request)
            emit_http_error_event(
                status_code=status.HTTP_403_FORBIDDEN,
                error_name="AccessDenied",
                error_message="Access denied: insufficient role",
                trace_id=request.headers.get("trace-id"),
                endpoint=request.url.path,
                method=request.method,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: insufficient role",
            )

    # --- Step 4/4: Auth flow complete ---
    logger.info(
        "  [4/4] ==> [AUTH] Auth complete — realm: %s, user: %s",
        realm_id,
        user_id,
    )
    _seed_hub_event_context(token=token, request=request)
    return TokenClaims(realm_id=realm_id, user_id=user_id, token_str=token, raw=payload)


async def _resolve_decision_mode(request: Request) -> str:
    """Resolve mode context sent to Decision API for policy checks."""
    path = request.url.path
    method = request.method.upper()

    # Chat endpoint: viewer allowed only in ask mode and denied in agent mode.
    if method == "POST" and path in {"/v1/chat/completions", "/v1/chat/completions/stream"}:
        try:
            payload = await request.json()
            if isinstance(payload, dict):
                ask_mode = payload.get("ask_mode")
                agentic_mode = payload.get("agentic_mode")

                if bool(ask_mode):
                    return "ask"

                if agentic_mode is not None:
                    return "agent" if bool(agentic_mode) else "ask"

                # Fallback when explicit mode flags are absent.
                classified_mode = await _classify_ask_agent_mode(request, payload)
                if classified_mode:
                    logger.info(
                        "[AUTH] Decision mode from classify_ask_agent_mode: %s (path=%s)",
                        classified_mode,
                        path,
                    )
                    return classified_mode

                return "agent"
        except Exception:
            logger.debug("[AUTH] Unable to parse chat request body for mode, defaulting to ask")
            return "ask"

    return "ask"


async def _classify_ask_agent_mode(request: Request, payload: dict) -> str | None:
    """Classify ask_agent payload by reusing JourneyBuilderService mid-journey intent detector."""
    try:
        tenant_id = request.headers.get("tenant-id", "").strip()
        if not tenant_id:
            logger.debug("[AUTH] classify_ask_agent_mode skipped: missing tenant-id header")
            return None

        tenant_config = _tenant_repo.get_tenant_config(tenant_id)
        if tenant_config is None:
            logger.debug(
                "[AUTH] classify_ask_agent_mode skipped: tenant config not found for tenant-id=%s",
                tenant_id,
            )
            return None

        messages_raw = payload.get("messages")
        if not isinstance(messages_raw, list) or not messages_raw:
            logger.debug("[AUTH] classify_ask_agent_mode skipped: payload.messages missing/empty")
            return None

        messages: list[ChatMessage] = []
        for msg in messages_raw:
            if isinstance(msg, dict):
                messages.append(ChatMessage.model_validate(msg))

        if not messages:
            logger.debug("[AUTH] classify_ask_agent_mode skipped: no valid ChatMessage entries")
            return None

        summary_obj = None
        summary = payload.get("conversation_summary")
        if isinstance(summary, dict):
            try:
                summary_obj = ConversationSummary.model_validate(summary)
            except Exception as exc:
                logger.debug(
                    "[AUTH] classify_ask_agent_mode ignored invalid conversation_summary: %s",
                    exc,
                )

        planning_mode = bool(payload.get("planning_mode", True))
        agentic_mode = bool(payload.get("agentic_mode", False))
        classifier_request = ChatCompletionRequest(
            messages=messages,
            conversation_summary=summary_obj,
            planning_mode=planning_mode,
            agentic_mode=agentic_mode,
        )

        _journey_builder = _get_journey_builder_service()
        has_workflow = bool(
            _journey_builder._extract_workflow_id_from_context(
                classifier_request,
                tenant_id=tenant_id,
                conversation_id=getattr(classifier_request, "conversation_id", None),
            )
        )
        has_active_form = _journey_builder._conversation_has_context_form(
            classifier_request.messages
        )
        logger.info(
            "[AUTH] classify_ask_agent_mode context flags: planning_mode=%s, agentic_mode=%s, has_workflow=%s, has_active_form=%s",
            planning_mode,
            agentic_mode,
            has_workflow,
            has_active_form,
        )

        intent = await _journey_builder._detect_mid_journey_intent(
            request=classifier_request,
            tenant_config=tenant_config,
            has_workflow=has_workflow,
            has_active_form=has_active_form,
        )
        # "general" => ask-mode query, "journey" => workflow/agent path
        mode = "ask" if intent == "general" else "agent"
        logger.info(
            "[AUTH] classify_ask_agent_mode decision via _detect_mid_journey_intent: intent=%s => mode=%s (tenant-id=%s, path=%s)",
            intent,
            mode,
            tenant_id,
            request.url.path,
        )
        return mode
    except Exception as exc:
        logger.warning("[AUTH] ask_agent fallback classification failed: %s", exc)
        return None
