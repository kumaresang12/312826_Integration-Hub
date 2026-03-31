"""
Shared configuration for all Integration Hub helper scripts.

To point at a different environment, change the values here.
All other scripts import from this module — no other file has hardcoded URLs or keys.
"""

# ── LiteLLM Gateway ─────────────────────────────────────────────────────────
LITELLM_BASE = "https://reinventionai-sandbox-litellm-api.riai-le.accenture.com"
LITELLM_KEY   = "sk-12345"
GATEWAY_MCP_URL = f"{LITELLM_BASE}/mcp/"
LITELLM_HEADERS = {
    "Authorization": f"Bearer {LITELLM_KEY}",
    "Content-Type": "application/json",
}

# ── Local Integration Hub ────────────────────────────────────────────────────
HUB_BASE    = "http://127.0.0.1:8787/v2"
HUB_KEY     = "riai-dev-key-2026-c9d5a3f7"
HUB_MCP_URL = f"{HUB_BASE}/mcp/"
HUB_HEADERS = {
    "x-api-key": HUB_KEY,
}

# ── Known inputs ─────────────────────────────────────────────────────────────
# Tools listed here are called with the given arguments.
# Tools NOT listed are called with {} — they will return a "missing param"
# MCP error, which still confirms the tool is reachable and the server is up.
# Add new entries here whenever a new tool needs non-empty inputs to exercise it.
GATEWAY_KNOWN_INPUTS: dict[str, dict] = {
    # umapskills
    "umapskills_-_fetch_resource":  {"resource_uri": "resource://skillz/creative-brief/instructions"},
    "umapskills_-_creative-brief":  {"task": "Generate a market research study to launch a new product"},

    # umapfetch
    "umapfetch_-_fetch":            {"url": "https://example.com"},

    # umaptavily (API key expired — all 5 will return HTTP 400 from Tavily)
    "umaptavily_-_tavily_search":   {"query": "AI trends 2026"},
    "umaptavily_-_tavily_extract":  {"urls": ["https://example.com"]},
    "umaptavily_-_tavily_crawl":    {"url": "https://example.com"},
    "umaptavily_-_tavily_map":      {"url": "https://example.com"},
    "umaptavily_-_tavily_research": {"input": "latest trends in AI"},  # needs 'input' not 'query'

    # umappollination
    "umappollination_-_generateImageUrl": {"prompt": "a red circle"},
    "umappollination_-_generateImage":    {"prompt": "a red circle"},
    "umappollination_-_generateText":     {"prompt": "describe the northern lights"},
    "umappollination_-_sayText":          {"text": "hello"},
    "umappollination_-_respondAudio":     {"prompt": "Hi", "voice": "alloy", "format": "mp3"},
    "umappollination_-_getDomains":       {"userId": "test-user"},
    "umappollination_-_checkAuthStatus":  {"sessionId": "test-session"},
    "umappollination_-_updateDomains":    {"userId": "test-user", "domains": ["example.com"]},
}

HUB_KNOWN_INPUTS: dict[str, dict] = {
    "search_agents":            {"query": "architect"},
    "search_marketplace_tools": {"query": "tavily"},
    "get_workflow_stage":       {"project_hash": "test-hash"},
    "advance_workflow":         {"project_hash": "test-hash"},
    "return_workflow":          {"project_hash": "test-hash"},
    "save_project":             {"project_hash": "test-hash", "project_name": "Health Check"},
    "save_memory":              {"title": "health-check", "content": "ok", "kind": "note"},
    "search_memory":            {"query": "health-check"},
    "get_memory":               {"memory_id": "00000000-0000-0000-0000-000000000000"},
    "create_agent":             {
        "agent_name": "test-health-check-agent",
        "description": "Temporary agent for health check testing",
        "system_prompt": "You are a test agent.",
        "stages": ["PLAN_READY"],
    },
    "publish_journey_agent":    {
        "agent_name": "test-publish-check",
        "description": "test",
        "nodes": [],
        "edges": [],
    },
    "run_journey_agent":        {"agent_name": "nonexistent-journey"},
    "get_execution_status":     {"execution_id": "00000000-0000-0000-0000-000000000000"},
}

# ── Known broken tools ────────────────────────────────────────────────────────
# Keeps a record so the test output can flag these without crying "regression".
# Update this dict when tools are fixed or newly broken.
KNOWN_BROKEN: dict[str, str] = {
    "umapfetch_-_fetch":                  "Python proxies arg incompatibility on server",
    "umaptavily_-_tavily_search":         "Tavily API key expired (HTTP 400)",
    "umaptavily_-_tavily_extract":        "Tavily API key expired (HTTP 400)",
    "umaptavily_-_tavily_crawl":          "Tavily API key expired (HTTP 400)",
    "umaptavily_-_tavily_map":            "Tavily API key expired (HTTP 400)",
    "umaptavily_-_tavily_research":       "Tavily API key expired (HTTP 400)",
    "umappollination_-_generateImage":    "Internal Server Error",
    "umappollination_-_sayText":          "HTTP 404 — endpoint removed",
    "umappollination_-_respondAudio":     "HTTP 404 — endpoint removed",
    "umappollination_-_startAuth":        "HTTP 404 — endpoint removed",
}
