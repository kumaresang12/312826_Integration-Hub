# Configuration Files for Sample Data

This directory contains JSON configuration files for sample/test data that gets loaded into the Integration Hub database during setup.

## Files

### `sample_tenant_configs.json`
Defines tenant configurations including LiteLLM proxy settings and feature flags.

**Structure:**
```json
[
  {
    "tenant_id": "string",           // Unique tenant identifier
    "tenant_name": "string",          // Display name
    "litellm_proxy_url": "string",    // LiteLLM proxy base URL
    "litellm_api_key": "string",      // API key for LiteLLM
    "mcp_server_urls": ["string"],    // Array of MCP server URLs
    "enable_fallback_agent": boolean  // Enable/disable fallback to universal agent
  }
]
```

**Example:**
```json
[
  {
    "tenant_id": "ihtenant1",
    "tenant_name": "Integration Hub Tenant 1",
    "litellm_proxy_url": "http://litellm-alb.us-east-1.elb.amazonaws.com",
    "litellm_api_key": "sk-12345",
    "mcp_server_urls": ["http://mcp1:8080", "http://mcp2:8080"],
    "enable_fallback_agent": true
  }
]
```

### `sample_agents.json`
Defines agent registry entries with their capabilities, skills, and connection details.

**Structure:**
```json
[
  {
    "agent_id": "string",                    // Unique agent identifier
    "agent_name": "string",                  // Display name
    "agent_type": "string",                  // Type (e.g., "openai-assistant")
    "provider": "string",                    // Provider (e.g., "openai")
    "agent_card": {                          // JSONB object with agent details
      "name": "string",
      "description": "string",
      "capabilities": ["string"],
      "requirements": ["string"],
      "tags": ["string"]
    },
    "api_base": "string",                    // API base URL
    "api_endpoint": "string",                // Specific endpoint
    "api_version": "string",                 // API version
    "auth_type": "string",                   // Auth type (e.g., "api_key")
    "api_key_required": boolean,             // Whether API key is required
    "litellm_model_name": "string",          // LiteLLM model name
    "config_json": {},                       // Additional config as JSON
    "skills": [                              // Array of skill objects
      {
        "skill_id": "string",
        "skill_name": "string",
        "category": "string",
        "proficiency_level": "string"
      }
    ],
    "supported_input_modes": ["string"],     // Input modes (text, image, etc.)
    "supported_output_modes": ["string"],    // Output modes
    "description": "string",                 // Agent description
    "version": "string",                     // Version
    "tags": ["string"],                      // Tags (use "universal" for fallback)
    "is_active": boolean                     // Active status
  }
]
```

### Cloud runtime auth types

Agents whose `runtime.http_config.auth` block targets a cloud runtime are
authenticated dynamically by the execution service. Supported `auth.type` values:

| `auth.type` | Runtime | Credentials in `auth` block |
|---|---|---|
| `azure_ad` | Azure AI Foundry | `tenant_id`, `client_id`, `client_secret`, optional `scope` |
| `gcp_service_account` | Vertex AI / GCP | `service_account_info` (object) **or** `service_account_json` (string), optional `scopes` |
| `sigv4` | AWS Bedrock AgentCore | `region`, optional `service` (default `bedrock-agentcore`), `access_key_id`, `secret_access_key`, optional `session_token` |

`azure_ad` and `gcp_service_account` produce a `Bearer` token injected as the
`Authorization` header. `sigv4` uses AWS Signature V4 request signing, applied at
the call site after the request is built (for both HTTP-direct and A2A dispatch).

> **SigV4 limitation:** only `application/json` and
> `application/x-www-form-urlencoded` bodies can be signed. `multipart/form-data`
> requests are sent unsigned with a logged warning.

See `bedrock-agentcore-sigv4-019`, `azure-ai-foundry-020`, and `vertex-ai-021` in
`sample_agents.json` for complete examples (they ship disabled — set
`enabled: true` and replace the placeholder credentials to use them).

## Usage

### Loading Sample Data

The `setup_database.py` script automatically loads these config files when setting up the database:

```bash
# Setup with sample data (default)
python src/helpers/setup_database.py

# Setup and drop existing tables first
python src/helpers/setup_database.py --drop-existing

# Setup without loading sample data
python src/helpers/setup_database.py --no-samples
```

### Customizing Sample Data

1. **Add a new tenant:**
   - Edit `sample_tenant_configs.json`
   - Add a new object to the array with your tenant details
   - Run setup script to load

2. **Add a new agent:**
   - Edit `sample_agents.json`
   - Add a new object with complete agent details
   - Ensure `skills` array contains all agent capabilities
   - Use `"universal"` tag if this should be a fallback agent
   - Run setup script to load

3. **Disable fallback agent for a tenant:**
   ```json
   {
     "tenant_id": "my_tenant",
     "enable_fallback_agent": false,
     ...
   }
   ```

### Environment-Specific Configs

You can create environment-specific config files:

```
config/
  sample_tenant_configs.json        # Default/development
  sample_tenant_configs.prod.json   # Production
  sample_agents.json                # Default/development
  sample_agents.prod.json           # Production
```

Then modify `setup_database.py` to load the appropriate files based on environment.

## Schema vs Config Separation

- **`schema.sql`**: Contains ONLY table definitions (CREATE TABLE, indexes, comments)
- **`config/*.json`**: Contains sample/test data (tenant configs, agents)

This separation provides:
- ✅ Easier sample data maintenance
- ✅ Environment-specific configurations
- ✅ Version control friendly (schema stable, configs changeable)
- ✅ No SQL escaping issues for complex JSON data
- ✅ Reusable data templates

## Validation

The setup script validates:
- JSON file syntax
- Required fields presence
- Data types
- Foreign key constraints (via PostgreSQL)

If validation fails, the script will show an error and the transaction will be rolled back.
