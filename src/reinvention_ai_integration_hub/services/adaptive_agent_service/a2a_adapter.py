"""
A2A Adapter Service
Handles configuration of adaptive agents for A2A integration.
Transforms simplified user input into complete A2A AgentCard following the A2A Protocol specification.
"""

import logging
import os
import re
from typing import Any
from uuid import uuid4

import httpx

logger = logging.getLogger(__name__)

# Agent infrastructure configuration
AGENT_CONFIG = {
    "base_url": os.getenv("AGENT_BASE_URL", "https://agents.construct.example.com"),
    "organization": os.getenv("AGENT_ORGANIZATION", "Construct AI"),
    "organization_url": os.getenv("AGENT_ORG_URL", "https://construct.example.com"),
    "protocol_binding": "HTTP+JSON",
    "protocol_version": "1.0",
    "default_capabilities": {
        "streaming": False,
        "pushNotifications": False,
        "stateTransitionHistory": False,
        "extendedAgentCard": False,
    },
    "default_input_modes": ["text/plain", "application/json"],
    "default_output_modes": ["text/plain", "application/json"],
    "default_icon_url": "https://construct.example.com/icons/adaptive-agent.png",
}


def generate_id(name: str) -> str:
    """Generate a valid Python identifier from a name.
    
    All agents get 'agent_' prefix for uniformity and to ensure valid Python identifiers.
    
    Rules:
    - Always starts with 'agent_' prefix
    - Followed by lowercase letters, numbers, underscores only
    - Cannot be empty
    """
    # Convert to lowercase, replace spaces/hyphens with underscores
    cleaned = (
        name.lower()
        .strip()
        .replace(" ", "_")
        .replace("-", "_")
        # Remove special chars except underscores
        .translate(str.maketrans("", "", "!@#$%^&*()+=[]{}|\\:;\"'<>,.?/~`"))
        .replace("__", "_")
        .strip("_")
    )
    
    # Fallback if somehow empty
    if not cleaned:
        cleaned = "default"
    
    # Always prepend 'agent_' for uniformity
    return f"agent_{cleaned}"


def generate_agent_url(agent_name: str) -> str:
    """Generate a unique agent URL based on the agent name."""
    agent_id = generate_id(agent_name)
    return f"{AGENT_CONFIG['base_url']}/a2a/{agent_id}/v1"


def generate_documentation_url(agent_name: str) -> str:
    """Generate documentation URL for the agent."""
    agent_id = generate_id(agent_name)
    return f"{AGENT_CONFIG['organization_url']}/docs/agents/{agent_id}"


def validate_agent_card(agent_card: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate the generated AgentCard against A2A spec requirements."""
    errors = []
    
    # Required fields validation
    if not agent_card.get("name"):
        errors.append("Agent name is required")
    if not agent_card.get("description"):
        errors.append("Agent description is required")
    if not agent_card.get("version"):
        errors.append("Agent version is required")
    
    # Supported interfaces validation
    interfaces = agent_card.get("supportedInterfaces", [])
    if not interfaces:
        errors.append("At least one supported interface is required")
    else:
        for idx, iface in enumerate(interfaces):
            if not iface.get("url"):
                errors.append(f"Interface {idx}: URL is required")
            if not iface.get("protocolBinding"):
                errors.append(f"Interface {idx}: Protocol binding is required")
            if not iface.get("protocolVersion"):
                errors.append(f"Interface {idx}: Protocol version is required")
    
    # Capabilities validation
    if not agent_card.get("capabilities"):
        errors.append("Capabilities object is required")
    
    # Input/Output modes validation
    if not agent_card.get("defaultInputModes"):
        errors.append("At least one default input mode is required")
    if not agent_card.get("defaultOutputModes"):
        errors.append("At least one default output mode is required")
    
    # Skills validation
    skills = agent_card.get("skills", [])
    if not skills:
        errors.append("At least one skill is required")
    else:
        for idx, skill in enumerate(skills):
            if not skill.get("id"):
                errors.append(f"Skill {idx}: ID is required")
            if not skill.get("name"):
                errors.append(f"Skill {idx}: Name is required")
            if not skill.get("description"):
                errors.append(f"Skill {idx}: Description is required")
    
    return len(errors) == 0, errors


def _fill_llm_secrets(tenant_config: Any | None) -> dict[str, str]:
    """Build LLM runtime secrets that point the adaptive agent at IH's LiteLLM proxy.

    The generated agent code reads three env vars at startup:
      - LLM_MODEL    — "openai/<alias>" format required when calling LiteLLM proxy
                       via the OpenAI-compatible API (e.g. "openai/bedrock-claude-sonnet-4-6")
      - LLM_API_BASE — OpenAI-compatible base URL; points at IH's proxy
      - LLM_API_KEY  — Bearer key for the proxy (may be empty/None)

    By reusing IH's own LiteLLM proxy the adaptive agent piggybacks on the same
    model routing, auth, and rate-limiting that IH uses for its own completions —
    no separate provider credentials are needed inside the agent's K8s Secret.
    """
    proxy_url: str = (
        getattr(tenant_config, "litellm_proxy_url", None)
        or os.getenv("LITELLM_PROXY_URL", "")
    )
    api_key: str = (
        getattr(tenant_config, "litellm_api_key", None)
        or os.getenv("LITELLM_PROXY_API_KEY", "")
        or ""
    )
    # CHAT_MODEL holds the bare alias (e.g. "bedrock-claude-sonnet-4-6").
    # The adaptive agent calls the proxy via the OpenAI-compatible API, so
    # the "openai/" prefix is always required.
    _chat_model = os.getenv("CHAT_MODEL", "bedrock-claude-sonnet-4-6")
    model: str = _chat_model if _chat_model.startswith("openai/") else f"openai/{_chat_model}"

    secrets: dict[str, str] = {"LLM_MODEL": model, "LLM_API_BASE": proxy_url}
    if api_key:
        secrets["LLM_API_KEY"] = api_key

    logger.info(
        "[A2A_ADAPTER] Filled LLM secrets from IH LiteLLM proxy — model=%s api_base=%s key_set=%s",
        model,
        proxy_url,
        bool(api_key),
    )
    # TODO: remove before merging — debug only
    logger.info("[A2A_ADAPTER] DEBUG secrets: %s", secrets)
    return secrets


def configure_adaptive_agent(
    config: dict[str, Any] | None,
    tenant_config: Any | None = None,
) -> dict[str, Any]:
    """
    Configure an adaptive agent from user input.
    Transforms simplified user input into a complete A2A AgentCard.

    Args:
        config: Configuration dictionary containing agent details
            Expected structure: {
                "config": {
                    "name": str,
                    "description": str,
                    "skills": [{
                        "name": str,
                        "description": str,
                        "tags": list[str],
                        "examples": list[str]
                    }]
                }
            }
        tenant_config: Optional TenantConfig — used to source LiteLLM proxy
            credentials when runtime_secrets are absent from the config.

    Returns:
        dict: Result containing status, agent_card, and validation info
    """
    logger.info("[A2A_ADAPTER] configure_adaptive_agent called")
    logger.info("[A2A_ADAPTER] Config received: %s", config)
    
    if not config:
        return {
            "status": "error",
            "message": "No configuration provided",
            "agent_card": None,
        }
    
    # Extract configuration fields
    agent_config = config.get("config", {})
    agent_name = agent_config.get("name", "")
    agent_description = agent_config.get("description", "")
    skills_input = agent_config.get("skills", [])
    
    # Validate required fields
    if not agent_name or not agent_description:
        return {
            "status": "error",
            "message": "Agent name and description are required",
            "agent_card": None,
        }
    
    if not skills_input or len(skills_input) == 0:
        return {
            "status": "error",
            "message": "At least one skill is required",
            "agent_card": None,
        }
    
    # Validate skills
    for skill in skills_input:
        if not skill.get("name") or not skill.get("description"):
            return {
                "status": "error",
                "message": "Each skill must have a name and description",
                "agent_card": None,
            }
    
    logger.info(
        "[A2A_ADAPTER] Processing adaptive agent - name: %s, description: %s, skills: %d",
        agent_name,
        agent_description,
        len(skills_input),
    )
    
    # Generate agent ID — UUID ensures uniqueness across users and name collisions
    agent_id = str(uuid4())
    agent_url = generate_agent_url(agent_name)
    
    # Convert skills to A2A format
    a2a_skills = []
    for skill in skills_input:
        skill_id = generate_id(skill.get("name", "skill"))
        a2a_skills.append({
            "id": skill_id,
            "name": skill.get("name", ""),
            "description": skill.get("description", ""),
            "tags": skill.get("tags", []),
            "examples": skill.get("examples", []),
            "inputModes": ["text/plain"],
            "outputModes": ["text/plain"]
        })
    
    # Use provided instructions as system prompt; fall back to auto-generated prompt
    instructions = agent_config.get("instructions", "")
    if instructions:
        system_prompt = instructions
        logger.info("[A2A_ADAPTER] Using provided instructions as system_prompt (%d chars)", len(instructions))
    else:
        system_prompt = f"""You are a {agent_name} with expertise in {agent_description}

## Core Competencies
{chr(10).join(f'- {skill["name"]}: {skill["description"]}' for skill in skills_input)}

## Behavior Guidelines
- **Structured approach** — follow a systematic methodology in your responses
- **Clear communication** — provide concise, actionable guidance
- **Best practices** — apply industry standards and proven patterns
- **Context awareness** — consider the broader implications of recommendations

When given a request, analyze the context, ask clarifying questions if needed, and provide comprehensive, well-structured responses with clear sections and actionable recommendations."""
        logger.info("[A2A_ADAPTER] No instructions provided — using auto-generated system_prompt")
    
    # Construct A2A Protocol v1.0 compliant AgentCard
    agent_card = {
        "id": agent_id,  # ASL expects 'id' field
        "domain": agent_config.get("domain", "General"),  # ASL requires 'domain'
        "agentId": agent_id,
        "name": agent_name,
        "description": agent_description,
        "version": "1.0.0",
        "supportedInterfaces": [
            {
                "url": agent_url,
                "protocol": AGENT_CONFIG["protocol_binding"],  # ASL expects 'protocol'
                "protocolBinding": AGENT_CONFIG["protocol_binding"],
                "protocolVersion": AGENT_CONFIG["protocol_version"]
            }
        ],
        "capabilities": {
            "streaming": AGENT_CONFIG["default_capabilities"]["streaming"],
            "pushNotifications": AGENT_CONFIG["default_capabilities"]["pushNotifications"],
            "stateTransitionHistory": AGENT_CONFIG["default_capabilities"]["stateTransitionHistory"]
        },
        "skills": a2a_skills,
        "defaultInputModes": AGENT_CONFIG["default_input_modes"],
        "defaultOutputModes": AGENT_CONFIG["default_output_modes"],
        "systemPrompt": system_prompt,  # ASL expects top-level systemPrompt
        "runtime_secrets": agent_config.get("runtime_secrets", {}),  # Pass through user-provided credentials
        "metadata": {
            "system_prompt": system_prompt  # Keep for compatibility
        }
    }
    
    logger.info(
        "[A2A_ADAPTER] Successfully generated agent config for '%s' (id: %s)",
        agent_name,
        agent_id,
    )
    
    # Log credential keys provided (without revealing values)
    runtime_secrets = agent_config.get("runtime_secrets") or {}
    if runtime_secrets:
        logger.info("[A2A_ADAPTER] Runtime secrets provided: %s", list(runtime_secrets.keys()))
    else:
        logger.warning("[A2A_ADAPTER] No runtime secrets provided — filling from IH LiteLLM proxy config")
        runtime_secrets = _fill_llm_secrets(tenant_config)

    # Inject resolved secrets back so agent_card carries them forward
    agent_card["runtime_secrets"] = runtime_secrets
    
    return {
        "status": "success",
        "message": f"Adaptive agent '{agent_name}' configured successfully",
        "agent_card": agent_card,
        "agent_name": agent_name,
        "agent_description": agent_description,
        "agent_id": agent_id,
    }


async def create_adaptive_agent_via_asl(
    agent_card: dict[str, Any],
    access_token: str,
    overwrite: bool = False,
) -> dict[str, Any]:
    """
    Call the Adaptive Agent Server (ASL) to create an agent from the AgentCard.

    Args:
        agent_card: The generated agent card configuration
        access_token: Bearer token for authentication
        overwrite: Whether to overwrite existing agent

    Returns:
        Response from ASL create endpoint containing agent_id and status

    Raises:
        HTTPException: If ASL call fails (re-raised from httpx errors)
    """
    from fastapi import HTTPException

    asl_url = os.getenv("ASL_URL", "http://localhost:8001")

    try:
        logger.info(
            "[A2A_ADAPTER] Calling ASL create endpoint: %s",
            f"{asl_url}/v1/adaptive-agents/create-from-agentcard",
        )

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{asl_url}/v1/adaptive-agents/create-from-agentcard",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "agent_card": agent_card,
                    "overwrite": overwrite,
                },
                timeout=120.0,
            )
            resp.raise_for_status()
            result = resp.json()

            logger.info(
                "[A2A_ADAPTER] ASL create successful: agent_id=%s",
                result.get("agent_id", "unknown"),
            )
            return result
            
    except httpx.HTTPStatusError as e:
        logger.error(
            "[A2A_ADAPTER] ASL create failed with status %s: %s",
            e.response.status_code,
            e.response.text,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Adaptive Agent Server error: {e.response.status_code}",
        )
    except httpx.RequestError as e:
        logger.error(
            "[A2A_ADAPTER] ASL request failed: %s", str(e)
        )
        raise HTTPException(
            status_code=503,
            detail="Adaptive Agent Server unavailable",
        )
    except Exception as e:
        logger.error(
            "[A2A_ADAPTER] Unexpected error calling ASL: %s", str(e)
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create adaptive agent: {str(e)}",
        )


async def build_adaptive_agent_via_asl(
    agent_id: str,
    access_token: str,
) -> dict[str, Any]:
    """
    Call the ASL to build a Docker image for an agent.
    
    Phase 2 Build: ASL delegates to Build Service for filesystem isolation.
    Agent code must already exist in S3 at: {s3_agent_prefix}/{user_id}/{agent_id}.tar.gz
    Note: user_id is extracted from the Bearer token by ASL (not sent in payload).

    Calls POST {ASL_URL}/v1/adaptive-agents/build.

    Args:
        agent_id: Agent identifier (e.g. "weather_agent_3f9a1c2b")
        access_token: Bearer token for authentication (user_id extracted from this)

    Returns:
        ASL response: {image_name, build_id, build_output}
        - image_name: Full image reference with tag (e.g. "localhost:5000/adaptive-agents/weather_agent:abc123")
        - build_id: Unique 8-character hex build identifier
        - build_output: Docker build logs

    Raises:
        HTTPException: On ASL service errors
    """
    from fastapi import HTTPException

    asl_url = os.getenv("ASL_URL", "http://localhost:8001").rstrip("/")
    endpoint = f"{asl_url}/v1/adaptive-agents/build"

    payload: dict[str, Any] = {"agent_id": agent_id}

    try:
        logger.info(
            "[A2A_ADAPTER] Calling ASL /v1/adaptive-agents/build: %s — agent_id=%s",
            endpoint,
            agent_id,
        )

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=300.0
            )
            resp.raise_for_status()
            result = resp.json()

        logger.info(
            "[A2A_ADAPTER] ASL /build successful: image_name=%s, build_id=%s",
            result.get("image_name", "unknown"),
            result.get("build_id", "unknown"),
        )
        return result

    except httpx.HTTPStatusError as e:
        logger.error(
            "[A2A_ADAPTER] ASL /build failed with status %s: %s",
            e.response.status_code,
            e.response.text,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Auxiliary Services Layer build error ({e.response.status_code}): {e.response.text[:400]}",
        )
    except httpx.RequestError as e:
        logger.error("[A2A_ADAPTER] ASL build request failed: %s", str(e))
        raise HTTPException(status_code=503, detail="Auxiliary Services Layer unavailable")
    except Exception as e:
        logger.error("[A2A_ADAPTER] Unexpected error calling ASL build: %s", str(e))
        raise HTTPException(status_code=500, detail=f"Failed to build adaptive agent: {str(e)}")


async def deploy_adaptive_agent_via_asl(
    agent_id: str,
    image_name: str,
    access_token: str,
    namespace: str = "adaptive-agents",
    deploy_mode: str = "local",
    runtime_secrets: dict[str, str] | None = None,
    env_config: dict[str, str] | None = None,
    litellm_url: str | None = None,
    litellm_api_key: str | None = None,
) -> dict[str, Any]:
    """
    Call the ASL to deploy a previously built agent image to Kubernetes.

    Calls POST {ASL_URL}/v1/adaptive-agents/deploy.

    Starting point: image_name is the full image reference returned by the
    /build endpoint (stored in local registry or ECR).  The agent port is
    hardcoded in the generated template — callers do not need to supply it.

    Args:
        agent_id: Agent ID (used for K8s resource names), e.g. "agent_foo"
        image_name: Full Docker image reference with tag (output of /build)
        access_token: Bearer token for ASL authentication
        namespace: Kubernetes namespace (default "adaptive-agents")
        runtime_secrets: Credentials (LLM keys, AWS creds, ...) for the K8s Secret
        env_config: Non-secret environment config for the K8s ConfigMap
        litellm_url: LiteLLM proxy URL the deployed agent should talk to (from tenant config)
        litellm_api_key: LiteLLM proxy API key (from tenant config)

    Returns:
        ASL response: {image_name, deployment_name, service_name, namespace, agent_url, registration}

    Raises:
        HTTPException: On ASL service errors
    """
    from fastapi import HTTPException

    asl_url = os.getenv("ASL_URL", "http://localhost:8001").rstrip("/")
    endpoint = f"{asl_url}/v1/adaptive-agents/deploy"

    payload: dict[str, Any] = {
        "agent_id": agent_id,
        "image_name": image_name,
        "namespace": namespace,
        "deploy_mode": deploy_mode,
    }
    if litellm_url:
        payload["litellm_url"] = litellm_url
    if litellm_api_key:
        payload["litellm_api_key"] = litellm_api_key
    if runtime_secrets:
        payload["runtime_secrets"] = runtime_secrets
    if env_config:
        payload["env_config"] = env_config

    try:
        logger.info(
            "[A2A_ADAPTER] Calling ASL /v1/adaptive-agents/deploy: %s — agent_id=%s image=%s ns=%s litellm_url=%s litellm_key=%s",
            endpoint,
            agent_id,
            image_name,
            namespace,
            litellm_url or "(none)",
            "set" if litellm_api_key else "(none)",
        )
        if runtime_secrets:
            logger.info(
                "[A2A_ADAPTER] Deploy runtime_secrets keys: %s",
                list(runtime_secrets.keys()),
            )

        async with httpx.AsyncClient() as client:
            # K8s deploy (image pull + pod readiness wait) can be slow
            resp = await client.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=300.0,
            )
            resp.raise_for_status()
            result = resp.json()

        logger.info(
            "[A2A_ADAPTER] ASL /deploy successful: deployment=%s service=%s url=%s",
            result.get("deployment_name", "unknown"),
            result.get("service_name", "unknown"),
            result.get("agent_url", "unknown"),
        )
        return result

    except httpx.HTTPStatusError as e:
        logger.error(
            "[A2A_ADAPTER] ASL /deploy failed with status %s: %s",
            e.response.status_code,
            e.response.text,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Auxiliary Services Layer deploy error ({e.response.status_code}): {e.response.text[:400]}",
        )
    except httpx.RequestError as e:
        logger.error("[A2A_ADAPTER] ASL deploy request failed: %s", str(e))
        raise HTTPException(status_code=503, detail="Auxiliary Services Layer unavailable")
    except Exception as e:
        logger.error("[A2A_ADAPTER] Unexpected error calling ASL deploy: %s", str(e))
        raise HTTPException(status_code=500, detail=f"Failed to deploy adaptive agent: {str(e)}")