"""
Manifest Transformer Service
Transforms SynOps marketplace agent manifests into Integration Hub AgentRegistryCreate format.
"""

import ipaddress
import logging
import re
import socket
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import httpx

from models.agent_registry import AgentRegistryCreate

logger = logging.getLogger(__name__)


def _slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def _derive_domain_prefix(domains: list) -> str:
    """Derive a short domain prefix from the manifest's domain list."""
    if not domains:
        return "agent"
    first_domain = domains[0].lower()
    # Map known domains to short prefixes
    domain_map = {
        "order-to-cash": "o2c",
        "accounts receivable": "o2c",
        "finance": "fin",
        "invoice processing": "i2p",
        "invoice-processing": "i2p",
    }
    for key, prefix in domain_map.items():
        if key in first_domain:
            return prefix
    return _slugify(first_domain)[:10]


def _build_agent_id(manifest: Dict[str, Any]) -> str:
    """Generate agent_id from domain prefix and stepName."""
    domains = manifest.get("domain", [])
    step_name = manifest.get("stepName", "unknown")
    prefix = _derive_domain_prefix(domains)
    slug = _slugify(step_name)
    return f"{prefix}-{slug}"


def _build_skills(manifest: Dict[str, Any]) -> list:
    """Transform usecases into skills format."""
    usecases = manifest.get("usecases", [])
    skills = []
    for i, uc in enumerate(usecases):
        skill = {
            "id": _slugify(uc.get("title", f"skill-{i+1}")),
            "name": uc.get("title", f"Skill {i+1}"),
            "description": uc.get("description", ""),
            "inputModes": ["text"],
            "outputModes": ["text"],
        }
        skills.append(skill)
    return skills


def _build_tags(manifest: Dict[str, Any]) -> list:
    """Build tags from domain, capabilities, and metadata keywords."""
    tags = []
    tags.extend(manifest.get("domain", []))
    tags.extend(manifest.get("capabilities", []))

    keywords_str = (
        manifest.get("catalogPolicies", {})
        .get("metaData", {})
        .get("tagsAndkeywords", "")
    )
    if keywords_str:
        tags.extend([k.strip() for k in keywords_str.split(",") if k.strip()])

    # Deduplicate while preserving order
    seen = set()
    unique_tags = []
    for tag in tags:
        tag_lower = tag.lower()
        if tag_lower not in seen:
            seen.add(tag_lower)
            unique_tags.append(tag)
    return unique_tags


def _detect_a2a_method(manifest: Dict[str, Any]) -> str:
    """Detect the A2A JSON-RPC method from the manifest's chat_test request."""
    try:
        message_str = (
            manifest.get("input_output", {})
            .get("input", {})
            .get("input_prompt", {})
            .get("chat_test", {})
            .get("request_body", {})
            .get("message", "")
        )
        if "message/send" in message_str:
            return "message/send"
        elif "tasks/send" in message_str:
            return "tasks/send"
    except (AttributeError, TypeError):
        pass
    return "tasks/send"


def _build_input_schema(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build input_schema from manifest input_parameters."""
    input_params = (
        manifest.get("input_output", {})
        .get("input", {})
        .get("input_parameters", {})
    )
    schema = {}
    for param in input_params.get("required", []):
        schema[param["name"]] = {
            "type": param.get("type", "string").lower(),
            "required": True,
            "description": param.get("description", ""),
        }
    for param in input_params.get("optional", []):
        entry = {
            "type": param.get("type", "string").lower(),
            "required": False,
            "description": param.get("description", ""),
        }
        if param.get("default") and param["default"] != "null":
            entry["default"] = param["default"]
        schema[param["name"]] = entry
    return schema


def _build_output_schema(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build output_schema from manifest output definition."""
    output_def = (
        manifest.get("input_output", {})
        .get("output", {})
        .get("output_schema", {})
    )
    properties = output_def.get("properties", {})
    schema = {}
    for key, value in properties.items():
        schema[key] = {
            "type": value.get("type", "object"),
            "description": value.get("description", ""),
        }
    return schema


def _build_auth_block(auth_config: Dict[str, Any]) -> Dict[str, Any]:
    """Build auth block for http_config from manifest authentication section."""
    if not auth_config:
        return {"type": "none"}

    auth_type = auth_config.get("type", "").lower()
    header_name = auth_config.get("headerName", "Authorization")
    prefix = auth_config.get("prefix", "Bearer")

    if auth_type == "jwt":
        block = {
            "type": "jwt",
            "token_endpoint": auth_config.get("tokenEndpoint", ""),
            "grant_type": auth_config.get("grantType", "client_credentials"),
            "client_id": auth_config.get("clientId", ""),
            "client_secret": auth_config.get("clientSecret", ""),
            "scope": auth_config.get("scope", ""),
            "header_name": header_name,
            "prefix": prefix,
        }
        # Only include fields that have values
        return {k: v for k, v in block.items() if v}
    elif auth_type == "username_password":
        block = {
            "type": "username_password",
            "token_url": auth_config.get("tokenUrl", ""),
            "username": auth_config.get("username", ""),
            "password": auth_config.get("password", ""),
            "content_type": auth_config.get("contentType", "application/json"),
            "token_field": auth_config.get("tokenField", "access_token"),
            "header_name": header_name,
            "prefix": prefix,
        }
        return {k: v for k, v in block.items() if v}
    elif auth_type == "api_key":
        return {
            "type": "api_key",
            "api_key": auth_config.get("apiKey", ""),
            "header_name": header_name,
        }
    else:
        return {"type": auth_type or "none"}


def _build_runtime(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build runtime configuration from deployment and input/output sections."""
    deployment = manifest.get("deployment", {})
    service_endpoint = deployment.get("service_endpoint", {})
    timeout = service_endpoint.get("timeout", {})
    raw_url = service_endpoint.get("base_url", "").rstrip("/")

    # Split URL at last "/" to separate base_url from execute path.
    # e.g. "https://host/o2c-a2a/api/a2a/analyze_customer_sentiment"
    #   -> base_url = "https://host/o2c-a2a/api/a2a"
    #   -> execute_path = "/analyze_customer_sentiment"
    # This avoids 307 redirects when using "/" as the execute path.
    parsed = urlparse(raw_url)
    url_path = parsed.path.rstrip("/")
    if url_path and "/" in url_path[1:]:  # has at least 2 path segments
        last_slash = url_path.rfind("/")
        base_path = url_path[:last_slash]
        execute_path = url_path[last_slash:]  # includes leading /
        base_url = f"{parsed.scheme}://{parsed.netloc}{base_path}"
    else:
        base_url = raw_url
        execute_path = "/"

    # Determine A2A method
    a2a_method = _detect_a2a_method(manifest)

    # Determine agent card path based on method type
    if a2a_method == "message/send":
        # Agent card lives under the agent's own path
        agent_card_path = f"{execute_path}/.well-known/agent-card.json"
    else:
        agent_card_path = "/agent-card"

    # Calculate timeout as single integer (use read_seconds)
    read_timeout = int(timeout.get("read_seconds", 120))

    # Extract auth config from deployment
    auth_config = (
        deployment.get("hasUI", {}).get("config", {}).get("authentication", {})
    )
    auth_block = _build_auth_block(auth_config)

    # Build static headers (auth token is resolved at runtime by auth provider)
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    http_config = {
        "auth": auth_block,
        "headers": headers,
        "timeout": read_timeout,
        "base_url": base_url,
        "endpoints": {
            "execute": {"path": execute_path},
            "agent_card": {"path": agent_card_path},
        },
        "http_method": "POST",
    }

    return {
        "type": "custom",
        "protocol": "a2a",
        "a2a_method": a2a_method,
        "http_config": http_config,
        "input_schema": _build_input_schema(manifest),
        "output_schema": _build_output_schema(manifest),
    }


def _build_marketplace_info(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build marketplace_info from ROI, pricing, and performance stats."""
    roi_value = manifest.get("roiAndValue", {})
    performance = manifest.get("performance_stats", [])
    return {
        "publisher": manifest.get("publisher", ""),
        "department": manifest.get("department", ""),
        "last_updated": manifest.get("lastUpdated", ""),
        "business_outcomes": roi_value.get("businessOutcomes", {}),
        "pricing": roi_value.get("pricing", {}),
        "performance_stats": performance,
        "category": manifest.get("category", []),
        "integration": manifest.get("integration", []),
    }


async def _fetch_agent_card(
    base_url: str, auth_config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Attempt to fetch the A2A agent card from the live agent URL.
    Tries common agent card paths. Returns empty dict on failure.
    """
    # Determine agent card paths to try
    paths_to_try = [
        "/.well-known/agent-card.json",
        "/agent-card",
    ]

    headers = {"Accept": "application/json"}

    # If auth config has a token endpoint, try to get a token first
    token = None
    if auth_config and auth_config.get("tokenEndpoint"):
        token = await _get_auth_token(auth_config)
        if token:
            headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
        for path in paths_to_try:
            url = base_url.rstrip("/") + path
            try:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    logger.info(f"Successfully fetched agent card from {url}")
                    return response.json()
            except Exception as e:
                logger.debug(f"Failed to fetch agent card from {url}: {e}")
                continue

    logger.warning(
        f"Could not fetch agent card from {base_url}. Storing empty agent_card."
    )
    return {}


async def _get_auth_token(auth_config: Dict[str, Any]) -> Optional[str]:
    """Attempt to get an OAuth token using client credentials from the manifest."""
    token_endpoint = auth_config.get("tokenEndpoint", "")
    client_id = auth_config.get("clientId", "")
    scope = auth_config.get("scope", "")

    if not all([token_endpoint, client_id, scope]):
        return None

    # We don't have client_secret from the manifest, so we can't actually authenticate.
    # Return None - the agent card fetch will try without auth.
    logger.debug(
        "Auth config found but client_secret not available in manifest. "
        "Attempting agent card fetch without authentication."
    )
    return None


def _is_public_ip_address(ip_str: str) -> bool:
    """Return True only for globally routable IP addresses."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    return not (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_reserved
        or ip_obj.is_multicast
        or ip_obj.is_unspecified
    )


def _validate_and_normalize_base_url(base_url: str) -> str:
    """
    Validate marketplace base_url to mitigate SSRF and return normalized URL.
    Allows only http/https and public destinations.
    """
    parsed = urlparse(base_url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Invalid base_url: only http/https URLs are allowed")

    if not parsed.hostname:
        raise ValueError("Invalid base_url: hostname is required")

    # Direct IP host
    try:
        ipaddress.ip_address(parsed.hostname)
        if not _is_public_ip_address(parsed.hostname):
            raise ValueError("Invalid base_url: private or internal IP is not allowed")
    except ValueError:
        # Hostname: resolve and ensure all resolved addresses are public
        try:
            addr_info = socket.getaddrinfo(parsed.hostname, parsed.port or 443, proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            raise ValueError("Invalid base_url: hostname could not be resolved")

        resolved_ips = {item[4][0] for item in addr_info}
        if not resolved_ips:
            raise ValueError("Invalid base_url: hostname could not be resolved")

        for resolved_ip in resolved_ips:
            if not _is_public_ip_address(resolved_ip):
                raise ValueError(
                    "Invalid base_url: hostname resolves to private or internal IP"
                )

    return base_url.rstrip("/")


def _validate_marketplace_manifest(manifest: Dict[str, Any]) -> None:
    """
    Validate required fields in a marketplace manifest.
    Raises ValueError with details if validation fails.
    """
    errors = []

    if not manifest.get("stepName"):
        errors.append("'stepName' is required")

    asset_type = manifest.get("assetType", "")
    if asset_type and asset_type not in ("Agent", "SynOps"):
        errors.append(
            f"'assetType' must be 'Agent' or 'SynOps', got '{asset_type}'"
        )

    deployment = manifest.get("deployment", {})
    service_endpoint = deployment.get("service_endpoint", {})
    if not service_endpoint.get("base_url"):
        errors.append("'deployment.service_endpoint.base_url' is required")

    if errors:
        raise ValueError(f"Manifest validation failed: {'; '.join(errors)}")


async def transform_marketplace_manifest(
    manifest: Dict[str, Any], tenant_id: str
) -> AgentRegistryCreate:
    """
    Transform a SynOps marketplace manifest into AgentRegistryCreate format.

    Args:
        manifest: Raw SynOps manifest dict
        tenant_id: Tenant ID from the request header

    Returns:
        AgentRegistryCreate ready for DB insertion

    Raises:
        ValueError: If manifest fails validation
    """
    _validate_marketplace_manifest(manifest)

    agent_id = _build_agent_id(manifest)
    step_name = manifest.get("stepName", "")
    description = manifest.get("description", "")
    version = manifest.get("version", "1.0.0")

    # Extract and validate URL (SSRF protection)
    deployment = manifest.get("deployment", {})
    service_endpoint = deployment.get("service_endpoint", {})
    base_url = _validate_and_normalize_base_url(service_endpoint.get("base_url", ""))

    # Try to fetch agent card dynamically
    auth_config = (
        deployment.get("hasUI", {}).get("config", {}).get("authentication")
    )
    agent_card = await _fetch_agent_card(base_url, auth_config)

    # Build skills from usecases
    skills = _build_skills(manifest)

    # If agent_card was fetched and has skills, prefer those
    if not agent_card.get("skills") and skills:
        agent_card["skills"] = skills

    # Enrich agent_card with basic info if fetched empty
    if not agent_card.get("name"):
        agent_card["name"] = step_name
        agent_card["description"] = description
        agent_card["version"] = version
        agent_card["url"] = base_url
        agent_card["provider"] = manifest.get("publisher", "")
        agent_card["skills"] = skills
        agent_card["capabilities"] = {
            "streaming": False,
            "pushNotifications": False,
        }

    return AgentRegistryCreate(
        agent_id=agent_id,
        tenant_id=tenant_id,
        agent_name=step_name,
        display_name=step_name,
        agent_type="a2a",
        provider="universal_provider",
        url=base_url,
        protocol_version="0.2.1",
        agent_card=agent_card,
        runtime=_build_runtime(manifest),
        skills=skills,
        supported_input_modes=["text"],
        supported_output_modes=["text"],
        description=description,
        version=version,
        tags=_build_tags(manifest),
        metadata=_build_marketplace_info(manifest),
        marketplace_info=manifest,
        status="active",
        enabled=True,
        is_active=True,
    )
