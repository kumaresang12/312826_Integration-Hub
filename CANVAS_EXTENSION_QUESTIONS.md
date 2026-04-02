# Canvas Extension Frontend - Tool Discovery & Filtering Questions

**Context:** The Integration Hub has successfully integrated 85 Pinkfish tools via LiteLLM MCP servers, but Canvas shows too many tools from diverse sources, causing the model to select broken/orphaned tools instead of the reliable Pinkfish tools.

---

## Question 1: Tool Discovery Mechanism

**How does Canvas currently discover and list available tools for the user?**

- [ ] Canvas reads from a centralized tool registry/manifest file
- [ ] Canvas queries LiteLLM at runtime to fetch available tools (e.g., `/v1/mcp/tools`)
- [ ] Canvas has a hardcoded list of built-in + marketplace tools
- [ ] Canvas uses multiple sources (hybrid approach)

**Why this matters:** Understanding the discovery method will help us determine where to filter or restrict tools.

---

## Question 2: Tool Filtering & Curation Capability

**Does Canvas support filtering or restricting tools by:**

- [ ] **By MCP server name** — Can restrict which MCP servers' tools are visible (e.g., only show `integration_hub` + `pinkfish`)?
- [ ] **By organization/tenant context** — Different users/teams see different tool sets?
- [ ] **By explicit allowlist** — Admin defines which specific tools are available?
- [ ] **No filtering** — Canvas shows everything available, no customization

**Why this matters:** This determines whether we can isolate Pinkfish tools from broken marketplace tools.

---

## Question 3: Canvas Configuration Storage

**Where is Canvas tool configuration stored/managed?**

- [ ] Canvas settings/preferences file (per-user or workspace config)
- [ ] VSCode extension settings (settings.json or extension manifest)
- [ ] Canvas backend/server configuration
- [ ] Environment variables or deploy-time config

**Why this matters:** Knowing where config lives tells us where to implement tool filtering changes.

---

## Question 4: Tool Selection Logic

**How does Canvas (or the model) decide which tool to use when multiple options exist?**

- [ ] Model picks based on tool descriptions and availability (no prioritization)
- [ ] Canvas uses tool scoring/ranking (e.g., popularity, reliability, freshness)
- [ ] Canvas sends system prompt instructions to prefer certain tools
- [ ] Canvas enforces tool order/priority list

**Why this matters:** This affects how reliable our Pinkfish tool usage will be in practice.

---

## Question 5: Broken/Orphaned Tools Visibility

**Are there specific broken/orphaned tools showing up in Canvas?**

- [ ] Yes — Stale marketplace integrations (Tavily, umaptools, search agents, etc.)
- [ ] Yes — Leftover from previous config/old MCP servers we're not using
- [ ] Yes — But we're not sure where they come from
- [ ] No — We're not seeing those tools currently

**Why this matters:** We need to identify and remove these from Canvas to improve model behavior.

---

## Question 6: MCP Server Configuration

**Does Canvas have a way to specify which MCP servers to connect to or recognize?**

- [ ] Yes — Canvas config file lists MCP server URLs/names (can enable/disable servers)
- [ ] Yes — Canvas auto-discovers from LiteLLM and we can configure which servers to use
- [ ] No — Canvas shows all available tools without per-server filtering

**Why this matters:** This is the primary lever for restricting Canvas to only our approved servers.

---

## Question 7: Implementation Path for Server Restriction

**If we wanted to restrict Canvas to ONLY show tools from `integration_hub` + `pinkfish` MCP servers, what's the implementation path?**

- [ ] Simple config file change — Provide new config and restart
- [ ] Canvas code change — Need developer to implement filtering logic
- [ ] Both — Config + code changes needed
- [ ] Not currently supported — Would be new feature to implement

**Why this matters:** This determines the scope and timeline for fixing the tool selection issue.

---

## Additional Context for Canvas Team

### Current State
- **2 MCP servers registered** in LiteLLM:
  - `integration_hub` — Hub's native tools
  - `pinkfish` — 85 tools from Pinkfish cloud gateway (web-search 12, web-scraping 4, pinkfish-sidekick 25, salesforce 34, microsoft-excel 10)

### Current Problem
- Canvas surface shows too many tools from multiple sources (built-in, marketplace, MCP)
- Model frequently chooses broken tools (Tavily, umaptools) instead of working Pinkfish tools
- This is not a backend issue (integration works, 85 tools loading correctly)
- This is a frontend tool-visibility/curation issue

### Desired Outcome
- Canvas restricted to **only** `integration_hub` + `pinkfish` MCP servers
- All Pinkfish tools reliably available to model
- Broken marketplace tools hidden from view
- Model behavior becomes predictable and reliable

### LiteLLM Details
- Proxy running on `http://localhost:4000`
- Endpoint for listing all tools: `GET /v1/mcp/tools`
- Endpoint for listing servers: `GET /v1/mcp/server`
- MCP servers registered with full URLs (e.g., `http://host.docker.internal:8787/v2/mcp/`)

---

## Next Steps

Once Canvas team answers these questions, we can determine:
1. Whether tool filtering is already supported or needs to be built
2. Where configuration changes need to be made
3. Whether backend allowlisting policy is also needed (optional hardening)
4. Timeline for implementation
