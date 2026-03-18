# Integration Hub API

A FastAPI-based backend for streaming and non-streaming chat completions with
tenant configuration, LiteLLM proxy, and MCP server integration.

## Features

- **Journey Builder API (Port 8001)**: Multi-tenant chat completion API
  - Streaming and non-streaming endpoints
  - Model selection via environment variable
  - MCP server integration
- **Single Database Architecture**: Both tables in `integration_hub_db`
  - `ih_tenant_configs`: Tenant configuration
  - `agent_registry`: Agent catalog (accessed internally by the journey builder)
- Bruno collection for easy API testing
- OpenAPI specification included
- Docker support

---

## Setup Instructions

### 1. Clone the Repository

```
git clone <your-repo-url>
cd integration-hub
```

### 2. Python Environment

Create and activate a virtual environment:

```
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 3. Install Dependencies

```
pip install -r requirements.txt
```

### 4. Database Setup

**Prerequisites**: PostgreSQL server running (local installation or remote)

**Step 1**: Configure your `.env` file with database credentials:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=integration_hub
DB_USER=postgres
DB_PASSWORD=your_password
```

**Step 2**: Run the setup script to create the database and tables:

```bash
# Create database and load schema with sample data
python src/helpers/setup_database.py

# Reset database (WARNING: destroys existing data)
python src/helpers/setup_database.py --drop-existing
```

The script will:

- Connect to your PostgreSQL server
- Create the `integration_hub` database if it doesn't exist
- Execute `schema.sql` to create tables and insert sample data

This creates two tables:

- `ih_tenant_configs`: Tenant configuration for LiteLLM proxy and MCP servers
- `agent_registry`: Agent catalog with 5 pre-configured agents (3 hyperscalar, 2
  framework)

**Note:**

- Run `python src/helpers/setup_database.py` (recommended), or
- Manually insert data from `config/sample_tenant_configs.json` and
  `config/sample_agents.json`

### 5. Environment Variables

Set the following in your `.env` file or environment:

```
DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/integration_hub_db
CHAT_MODEL=bedrock-claude-3-5-sonnet  # or bedrock-claude-3-haiku
```

### 6. Start the Server

```bash
python start_server.py
```

The Journey Builder API will be available at: http://localhost:8001

### 7. LiteLLM Proxy

- Ensure your LiteLLM proxy is running and accessible at the URL specified in
  your tenant config (e.g., http://localhost:4000).
- The API key in the tenant config must match what LiteLLM expects.

### 8. Testing

```bash
pytest tests/
```

### 9. Bruno API Collection

- Import the Bruno collection from `bruno-collection/` folder into Bruno client
  for ready-to-use API requests.
- The collection includes:
  - Chat Completion (Non-Streaming)
  - Chat Completion (Streaming)

---

## API Endpoints

#### POST /v1/chat/completions

- Standard chat completion
- Request body:
  - `messages`: List of chat messages (role, content)
  - Other OpenAI-compatible fields (optional)
- The model is always set from the `CHAT_MODEL` environment variable.

#### POST /v1/chat/completions/stream

- Streaming chat completion (Server-Sent Events)
- Same request body as above

---

## Folder Structure

```
integration-hub/
├── src/
│   ├── __init__.py
│   ├── app.py                           # Journey Builder API (port 8001)
│   ├── agent_matching/
│   │   └── llm_agent_matcher.py         # LLM-powered workflow-to-agent matching
│   ├── core/
│   ├── helpers/
│   │   ├── setup_database.py            # Database setup script
│   │   └── stream_response_builder.py
│   ├── models/
│   │   ├── chat_completion.py
│   │   └── agent_registry.py            # Agent registry Pydantic models
│   ├── repositories/
│   │   └── agent_registry_repository.py # Database CRUD operations
│   ├── services/
│   │   ├── journey_builder_service.py
│   │   └── agent_registry_service.py    # Internal agent registry access
│   └── tenantconfig/
│       └── database.py                  # TenantConfigTable + AgentRegistryTable
├── tests/
│   └── start_agent_registry_server.py   # Test server for agent registry (port 7000)
├── bruno-collection/
│   ├── bruno.json
│   ├── collection.bru
│   ├── Chat Completion (Non-Streaming).bru
│   └── Chat Completion (Streaming).bru
├── spikes/
│   ├── HUB-001/   # Temporal workflow integration
│   ├── HUB-002/   # MCP server integration
│   ├── HUB-003/   # Manifest compiler
│   ├── HUB-004/   # Kafka integration
│   ├── HUB-005/   # Connector implementations
│   ├── HUB-006/   # Additional integrations
│   ├── MEM-001/   # Memory management
│   ├── SHARED-001/ # Shared utilities
│   └── SHARED-002/ # Shared components
├── config/
│   ├── sample_tenant_configs.json       # Sample tenant configurations
│   └── sample_agents.json               # Sample agent registry data
├── start_server.py                      # Start Journey Builder API
├── Dockerfile
├── openapi.yaml
├── project.json
├── pyproject.toml
├── requirements.txt
├── schema.sql                           # Database schema (both tables)
└── README.md
```

---

## Notes

- All model selection is controlled by the `CHAT_MODEL` environment variable
- **Single Database:** Both `ih_tenant_configs` and `agent_registry` tables in
  `integration_hub`
- **Agent Registry:**
  - 5 pre-configured agents in the database (3 hyperscalar: AWS Bedrock, Azure
    AI Foundry, GCP; 2 framework: LangGraph, CrewAI)
  - Accessed internally by the journey builder service
  - Test server available in `tests/start_agent_registry_server.py` for
    development
- For any issues with LiteLLM proxy, check its logs and ensure the correct API
  key and model are provisioned
- The `spikes/` folder contains experimental implementations and
  proof-of-concept integrations

---

## License

MIT
