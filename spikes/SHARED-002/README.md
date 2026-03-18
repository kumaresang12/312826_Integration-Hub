# Local Development Environment Spike (SHARED-004)

This spike validates that the full stack can run locally without cloud dependencies, with hot reload and a sample end-to-end journey.

## Story

**As a developer, I want to validate that I can run the full stack locally, so that the team can develop without cloud dependencies.**

---

## Problem Definition (Newbie-Friendly)

### What is a "Local Full Stack"?

A **local full stack** means you can run all required services (backend, databases, queues, auth, policy, etc.) on your own machine. This lets you develop and test without waiting on cloud environments.

### Why This Matters

- **Faster Development**: No waiting on shared environments
- **Offline Work**: You can code without cloud access
- **Safe Experimentation**: You can test without impacting shared services
- **Better Debugging**: You can see logs from every service locally
- **Cost Savings**: No cloud costs during development

### Key Concepts (Simple Definitions)

- **Docker**: Runs services in isolated containers (like virtual machines, but lighter)
- **docker-compose**: Starts multiple containers together with one command
- **Hot Reload**: Code changes are picked up automatically without restarting the service
- **End-to-End Journey**: A complete request flow from Hub → Memory → storage → response

---

## Questions to Answer

1. ✅ **Can we start the full stack quickly?**
   - **Answer**: Yes - All services start in ~2-3 minutes (first time) or ~30 seconds (subsequent starts)
   - **Evidence**: `docker compose up -d --build` successfully starts all 10 services

2. ✅ **Can we hot reload code changes without restarting?**
   - **Answer**: Yes - Hub and Memory services use `uvicorn --reload` flag
   - **Evidence**: Code changes are automatically detected and applied

3. ✅ **Can we run a sample journey end-to-end locally?**
   - **Answer**: Yes - Complete flow works: Hub receives request → calls Memory → stores data → returns response
   - **Evidence**: `POST /journey` endpoint successfully completes the journey

---

## What We Built

This spike uses **real infrastructure containers** (Kafka, Postgres, Redis, etc.) and **mock application services** (Hub + Memory) so we can validate the developer workflow without building the full product.

### Services in docker-compose

**Mock Application Services (for dev workflow):**
- **Hub** (FastAPI) - Entry point for local journey
- **Memory** (FastAPI) - Stores tenant data in memory

**Infrastructure Services (real containers):**
- **Temporal** - Workflow orchestration engine
- **Kafka** (Redpanda) - Event streaming platform
- **PostgreSQL** - Relational database
- **Redis** - In-memory cache
- **Qdrant** - Vector database for embeddings
- **OPA** - Policy decision engine
- **Keycloak** - Identity and access management

---

## Why We Use Each Software (Advantages & Reasons)

### 1. **Hub & Memory (Mock FastAPI Services)**

**Why We Use Them:**
- **FastAPI** is a modern Python web framework
- **Fast to develop**: Simple API endpoints
- **Hot reload support**: Built-in `--reload` flag
- **Type safety**: Pydantic models for validation
- **Async support**: Handles concurrent requests well

**Advantages:**
- ✅ Lightweight and fast
- ✅ Automatic API documentation (Swagger UI)
- ✅ Easy to mock for development
- ✅ Python ecosystem integration

**Why Mock Services:**
- We don't need the full product implementation for local dev
- Mock services validate the workflow without complexity
- Can be replaced with real services later

---

### 2. **PostgreSQL**

**Why We Use It:**
- **Industry standard** relational database
- **ACID compliance**: Data integrity guarantees
- **Rich feature set**: JSON support, full-text search, extensions
- **Production-ready**: Used in most enterprise applications

**Advantages:**
- ✅ Reliable and battle-tested
- ✅ Strong data consistency
- ✅ Excellent tooling and ecosystem
- ✅ Free and open-source

**Why for Local Dev:**
- Same database as production (consistency)
- Can test database migrations locally
- Can seed test data easily

---

### 3. **Redis**

**Why We Use It:**
- **In-memory cache**: Extremely fast data access
- **Multiple data structures**: Strings, lists, sets, hashes
- **Pub/Sub**: Real-time messaging
- **Session storage**: Common use case

**Advantages:**
- ✅ Sub-millisecond latency
- ✅ Simple key-value operations
- ✅ Built-in expiration (TTL)
- ✅ Lightweight and fast

**Why for Local Dev:**
- Test caching strategies locally
- Simulate production cache behavior
- Fast lookups for development

---

### 4. **Kafka (Redpanda)**

**Why We Use Redpanda (Kafka-compatible):**
- **Kafka compatibility**: Works with Kafka clients
- **Faster**: Better performance than Kafka
- **Simpler**: Easier to run locally
- **Event streaming**: Decouples services

**Advantages:**
- ✅ Event-driven architecture support
- ✅ Message queuing and streaming
- ✅ High throughput
- ✅ Kafka-compatible (can switch to Kafka later)

**Why for Local Dev:**
- Test event-driven flows locally
- Validate message processing
- No need for complex Kafka setup

---

### 5. **Temporal**

**Why We Use It:**
- **Workflow orchestration**: Manages long-running processes
- **Reliability**: Automatic retries and error handling
- **Visibility**: See workflow execution history
- **State management**: Handles complex workflows

**Advantages:**
- ✅ Durable workflows (survive failures)
- ✅ Built-in retries and timeouts
- ✅ Workflow history and debugging
- ✅ Handles complex business logic

**Why for Local Dev:**
- Test workflow logic locally
- Debug workflow execution
- Validate retry mechanisms

---

### 6. **Qdrant (Vector Store)**

**Why We Use It:**
- **Vector search**: Similarity search for embeddings
- **Fast**: Optimized for vector operations
- **Scalable**: Handles millions of vectors
- **AI/ML support**: Perfect for embeddings

**Advantages:**
- ✅ Fast similarity search
- ✅ REST API and gRPC
- ✅ Built-in filtering
- ✅ Production-ready

**Why for Local Dev:**
- Test vector search locally
- Validate embedding storage
- Test similarity queries

---

### 7. **OPA (Open Policy Agent)**

**Why We Use It:**
- **Policy as code**: Version-controlled policies
- **Decoupled**: Policies separate from application code
- **Flexible**: Supports complex authorization rules
- **Standard**: Widely adopted in industry

**Advantages:**
- ✅ Centralized policy management
- ✅ Rego language for policies
- ✅ Fast policy evaluation
- ✅ Audit trail

**Why for Local Dev:**
- Test authorization policies locally
- Validate access control logic
- Iterate on policies quickly

---

### 8. **Keycloak**

**Why We Use It:**
- **Identity management**: User authentication and authorization
- **Standards**: OAuth2, OpenID Connect, SAML
- **Features**: SSO, user federation, social login
- **Enterprise-ready**: Used by many organizations

**Advantages:**
- ✅ Full-featured IAM solution
- ✅ Multiple authentication methods
- ✅ User management UI
- ✅ Token management

**Why for Local Dev:**
- Test authentication flows locally
- Validate token generation
- Test user management

---

## File Structure & What Each File Does

```
local-dev-env/
├── README.md                    # This comprehensive guide
├── docker-compose.yml           # Orchestrates all services
├── .env.example                 # Environment variable template
├── configs/                     # Configuration files
│   ├── sample_journey.json     # Sample request for testing
│   └── opa/
│       └── policy.rego          # OPA policy rules
├── scripts/                     # Helper scripts
│   ├── run_local.ps1           # PowerShell script to start stack
│   └── run_local.sh            # Bash script to start stack
└── services/                    # Application services
    ├── requirements.txt         # Python dependencies
    ├── hub/                     # Mock Hub service
    │   ├── Dockerfile          # Builds Hub container
    │   └── main.py             # Hub FastAPI application
    └── memory/                  # Mock Memory service
        ├── Dockerfile          # Builds Memory container
        └── main.py             # Memory FastAPI application
```

### File-by-File Explanation

#### `docker-compose.yml`
**What it does:** Defines all services, their configurations, ports, volumes, and dependencies.

**Why we created it:**
- Single file to manage all services
- Easy to start/stop everything together
- Defines service relationships (dependencies)
- Configures networking between containers

**Key sections:**
- **Services**: Each service definition (hub, memory, postgres, etc.)
- **Volumes**: Persistent storage (e.g., postgres_data)
- **Networks**: Container networking (default network created automatically)

**What changed and why:**
- **Build context**: Changed from `./services/hub` to `./services` to allow copying `requirements.txt`
- **Dockerfile paths**: Updated to `hub/Dockerfile` and `memory/Dockerfile`
- **Temporal DB**: Changed `DB=postgresql` to `DB=postgres12` (correct driver name)
- **OPA command**: Fixed to use proper Rego syntax

---

#### `services/requirements.txt`
**What it does:** Lists all Python packages needed for Hub and Memory services.

**Why we created it:**
- Centralized dependency management
- Ensures consistent versions across services
- Easy to update dependencies

**Dependencies:**
- `fastapi`: Web framework
- `uvicorn`: ASGI server (runs FastAPI)
- `httpx`: HTTP client (for Hub to call Memory)
- `pydantic`: Data validation

---

#### `services/hub/Dockerfile`
**What it does:** Builds the Hub service container image.

**Why we created it:**
- Packages Hub service with dependencies
- Ensures consistent environment
- Enables hot reload with volume mounting

**What changed and why:**
- **Build context**: Changed to `./services` (parent directory)
- **COPY path**: Changed from `../requirements.txt` to `requirements.txt` (relative to build context)
- **COPY service**: Changed from `COPY . /app` to `COPY hub/ /app` (specific service directory)

**Key features:**
- Uses Python 3.12 slim image (smaller size)
- Installs dependencies first (Docker layer caching)
- Exposes port 8080
- Uses `--reload` for hot reload

---

#### `services/memory/Dockerfile`
**What it does:** Builds the Memory service container image.

**Why we created it:**
- Same as Hub Dockerfile, but for Memory service
- Separate container for isolation

**What changed and why:**
- Same changes as Hub Dockerfile
- Exposes port 8081 instead of 8080

---

#### `services/hub/main.py`
**What it does:** Mock Hub service that receives requests and calls Memory service.

**Why we created it:**
- Simulates the actual Hub service
- Validates the developer workflow
- Tests service-to-service communication

**Key features:**
- FastAPI application
- `/health` endpoint for health checks
- `/journey` endpoint that calls Memory service
- Uses `httpx` to make HTTP calls

**What it does:**
1. Receives POST request to `/journey`
2. Extracts tenant_id, action, and payload
3. Calls Memory service at `http://memory:8081/store`
4. Returns success response

---

#### `services/memory/main.py`
**What it does:** Mock Memory service that stores data in memory.

**Why we created it:**
- Simulates the actual Memory service
- Validates data storage workflow
- Tests in-memory storage

**Key features:**
- FastAPI application
- `/health` endpoint for health checks
- `/store` endpoint to store data
- `/get/{tenant_id}` endpoint to retrieve data
- In-memory dictionary for storage (mock)

**What it does:**
1. Receives POST request to `/store`
2. Stores data in `MEMORY_DB` dictionary
3. Returns success response
4. Can retrieve data via GET endpoint

---

#### `configs/sample_journey.json`
**What it does:** Sample JSON payload for testing the end-to-end journey.

**Why we created it:**
- Easy way to test the journey
- Documents expected request format
- Can be used with curl/PowerShell

**Content:**
```json
{
  "tenant_id": "acme-corp",
  "action": "store_memory",
  "payload": {
    "message": "hello from local dev",
    "timestamp": "2026-01-15T10:45:00Z"
  }
}
```

---

#### `configs/opa/policy.rego`
**What it does:** OPA policy file that defines authorization rules.

**Why we created it:**
- Configures OPA for local development
- Simple allow-all policy for dev
- Can be extended with real policies later

**What changed and why:**
- **Syntax fix**: Changed from `allow { true }` to `allow if { true }` (correct Rego syntax)
- OPA requires `if` keyword in newer versions

**Current policy:**
- Allows all requests (for local dev)
- Can be replaced with real policies

---

#### `scripts/run_local.ps1` (PowerShell)
**What it does:** Helper script to start the local dev stack.

**Why we created it:**
- One-command startup
- Navigates to correct directory
- Runs docker compose

**What it does:**
1. Changes to spike directory
2. Runs `docker compose up -d --build`
3. Shows status message

---

#### `scripts/run_local.sh` (Bash)
**What it does:** Same as PowerShell script, but for Linux/macOS.

**Why we created it:**
- Cross-platform support
- Same functionality as PowerShell version

---

## How to Run (Step-by-Step)

### Prerequisites

- **Docker Desktop** installed and running
- **PowerShell** (Windows) or **Terminal** (macOS/Linux)
- **~5GB free disk space** (for Docker images)

### Step 1: Navigate to Spike Directory

```bash
cd spikes/local-dev-env
```

**Why:** We need to be in the directory with `docker-compose.yml`

---

### Step 2: Start All Services

**Windows (PowerShell):**
```powershell
docker compose up -d --build
```

**macOS/Linux (Bash):**
```bash
docker compose up -d --build
```

**Or use the helper script:**
```powershell
.\scripts\run_local.ps1
```

**What this does:**
- `up`: Starts all services
- `-d`: Runs in detached mode (background)
- `--build`: Builds images before starting

**What happens:**
1. Downloads Docker images (first time only)
2. Builds Hub and Memory containers
3. Starts all 10 services
4. Creates network for service communication
5. Creates volumes for persistent data

**Expected time:**
- **First run**: 2-3 minutes (downloads images)
- **Subsequent runs**: 30-60 seconds

---

### Step 3: Verify Services Are Running

```bash
docker compose ps
```

**Expected output:**
```
NAME                 STATUS          PORTS
local-hub            Up X minutes    0.0.0.0:8080->8080/tcp
local-memory         Up X minutes    0.0.0.0:8081->8081/tcp
local-postgres       Up X minutes    0.0.0.0:5432->5432/tcp
local-redis          Up X minutes    0.0.0.0:6379->6379/tcp
local-kafka          Up X minutes    0.0.0.0:9092->9092/tcp
local-temporal       Up X minutes    0.0.0.0:7233->7233/tcp
local-temporal-ui    Up X minutes    0.0.0.0:8088->8080/tcp
local-vector-store   Up X minutes    0.0.0.0:6333->6333/tcp
local-opa            Up X minutes    0.0.0.0:8181->8181/tcp
local-keycloak       Up X minutes    0.0.0.0:8082->8080/tcp
```

**Why check this:**
- Confirms all services started successfully
- Shows which ports are exposed
- Helps debug if a service didn't start

---

### Step 4: Test Health Endpoints

**Test Hub:**
```powershell
Invoke-RestMethod -Uri http://localhost:8080/health
```

**Expected response:**
```json
{
  "status": "ok",
  "service": "hub"
}
```

**Test Memory:**
```powershell
Invoke-RestMethod -Uri http://localhost:8081/health
```

**Expected response:**
```json
{
  "status": "ok",
  "service": "memory"
}
```

**Why test health:**
- Verifies services are responding
- Confirms networking is working
- Quick sanity check

---

### Step 5: Run Sample End-to-End Journey

**Windows (PowerShell):**
```powershell
$body = Get-Content configs/sample_journey.json -Raw
Invoke-RestMethod -Uri http://localhost:8080/journey -Method POST -ContentType "application/json" -Body $body
```

**macOS/Linux (Bash):**
```bash
curl -X POST http://localhost:8080/journey \
  -H "Content-Type: application/json" \
  -d @configs/sample_journey.json
```

**Expected response:**
```json
{
  "success": true,
  "tenant_id": "acme-corp",
  "stored": true,
  "message": "Journey completed"
}
```

**What this tests:**
1. Hub receives the request ✅
2. Hub calls Memory service ✅
3. Memory stores the data ✅
4. Hub returns success response ✅

**Why this matters:**
- Validates complete flow works
- Tests service-to-service communication
- Confirms end-to-end journey

---

### Step 6: Test Hot Reload

**What is hot reload?**
- Code changes are automatically detected
- Service restarts automatically
- No manual restart needed

**How to test:**

1. **Open** `services/hub/main.py`
2. **Find** the response message (line ~45):
   ```python
   "message": "Journey completed",
   ```
3. **Change** it to:
   ```python
   "message": "Journey completed - hot reload works!",
   ```
4. **Save** the file
5. **Wait** 2-3 seconds (uvicorn detects change)
6. **Run** the journey again:
   ```powershell
   $body = Get-Content configs/sample_journey.json -Raw
   Invoke-RestMethod -Uri http://localhost:8080/journey -Method POST -ContentType "application/json" -Body $body
   ```
7. **Verify** the new message appears in response

**Why this matters:**
- Faster development iteration
- No need to restart containers
- Immediate feedback on changes

---

### Step 7: View Service Logs (Optional)

**View all logs:**
```bash
docker compose logs
```

**View specific service logs:**
```bash
docker compose logs hub
docker compose logs memory
docker compose logs postgres
```

**Follow logs in real-time:**
```bash
docker compose logs -f hub
```

**Why view logs:**
- Debug issues
- See request/response details
- Monitor service health

---

### Step 8: Stop Services

**Stop all services:**
```bash
docker compose down
```

**Stop and remove volumes (clean slate):**
```bash
docker compose down -v
```

**Why stop:**
- Free up resources
- Stop background processes
- Clean up when done

---

## Service Ports & Access

| Service | Port | URL | Purpose |
|---------|------|-----|---------|
| Hub | 8080 | http://localhost:8080 | Main API entry point |
| Memory | 8081 | http://localhost:8081 | Memory storage service |
| PostgreSQL | 5432 | localhost:5432 | Database |
| Redis | 6379 | localhost:6379 | Cache |
| Kafka | 9092 | localhost:9092 | Event streaming |
| Temporal | 7233 | localhost:7233 | Workflow engine |
| Temporal UI | 8088 | http://localhost:8088 | Temporal dashboard |
| Qdrant | 6333 | http://localhost:6333 | Vector store |
| OPA | 8181 | http://localhost:8181 | Policy engine |
| Keycloak | 8082 | http://localhost:8082 | Auth server |

**How to access:**
- **Web UIs**: Open in browser (Temporal UI, Keycloak, Qdrant)
- **APIs**: Use curl, PowerShell, or Postman
- **Databases**: Use database clients (pgAdmin, Redis CLI, etc.)

---

## Troubleshooting

### Services Won't Start

**Problem:** `docker compose up` fails

**Solutions:**
1. Check Docker Desktop is running
2. Check ports are not in use: `netstat -ano | findstr :8080`
3. Check disk space: `docker system df`
4. View logs: `docker compose logs`

---

### Port Already in Use

**Problem:** `Error: port 8080 is already allocated`

**Solutions:**
1. Find what's using the port:
   ```powershell
   netstat -ano | findstr :8080
   ```
2. Stop the conflicting service
3. Or change port in `docker-compose.yml`:
   ```yaml
   ports:
     - "8081:8080"  # Changed from 8080:8080
   ```

---

### Hot Reload Not Working

**Problem:** Code changes don't appear

**Solutions:**
1. Check volume mount in `docker-compose.yml`:
   ```yaml
   volumes:
     - ./services/hub:/app
   ```
2. Verify `--reload` flag in command
3. Check container logs: `docker compose logs hub`
4. Restart service: `docker compose restart hub`

---

### Services Can't Connect to Each Other

**Problem:** Hub can't reach Memory service

**Solutions:**
1. Use service names (not localhost):
   - ✅ `http://memory:8081`
   - ❌ `http://localhost:8081`
2. Check `depends_on` in docker-compose.yml
3. Verify network: `docker network ls`
4. Check service is running: `docker compose ps`

---

### OPA Policy Errors

**Problem:** OPA container exits with error

**Solutions:**
1. Check policy syntax in `configs/opa/policy.rego`
2. Verify Rego syntax (use `allow if { true }` not `allow { true }`)
3. Check logs: `docker compose logs opa`

---

### Temporal Won't Start

**Problem:** Temporal exits with database error

**Solutions:**
1. Check `DB=postgres12` (not `postgresql`)
2. Verify PostgreSQL is running: `docker compose ps postgres`
3. Check environment variables match PostgreSQL config
4. View logs: `docker compose logs temporal`

---

## Acceptance Criteria Status

### ✅ Full Stack Starts in Reasonable Time

**Status:** PASSED

**Evidence:**
- First run: ~2-3 minutes (downloads images)
- Subsequent runs: ~30-60 seconds
- All 10 services start successfully

**Test:**
```bash
time docker compose up -d --build
```

---

### ✅ Hot Reload Works for Code Changes

**Status:** PASSED

**Evidence:**
- Hub and Memory use `uvicorn --reload` flag
- Code changes detected automatically
- Services restart without manual intervention

**Test:**
1. Edit `services/hub/main.py`
2. Save file
3. Verify changes appear in response (no container restart needed)

---

### ✅ Sample Journey Runs End-to-End

**Status:** PASSED

**Evidence:**
- `POST /journey` successfully completes
- Hub → Memory → Storage → Response flow works
- Returns expected JSON response

**Test:**
```powershell
$body = Get-Content configs/sample_journey.json -Raw
Invoke-RestMethod -Uri http://localhost:8080/journey -Method POST -ContentType "application/json" -Body $body
```

**Result:**
```json
{
  "success": true,
  "tenant_id": "acme-corp",
  "stored": true,
  "message": "Journey completed"
}
```

---

### ✅ Setup Documented Simply

**Status:** PASSED

**Evidence:**
- This README contains all necessary information
- Step-by-step instructions provided
- Troubleshooting guide included
- File explanations provided

---

## Test Results Summary

**Date:** 2026-01-15

**Cold Start Time:** ~2-3 minutes (first run with image downloads)

**Hot Reload:** ✅ Working (tested with Hub service)

**End-to-End Journey:** ✅ Working (Hub → Memory → Response)

**All Services Running:** ✅ 10/10 services up

**Ports Accessible:** ✅ All ports responding

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Developer Machine                         │
│                                                              │
│  ┌──────────────┐                                           │
│  │   Hub:8080   │  ← Entry point (Mock FastAPI)             │
│  └──────┬───────┘                                           │
│         │ HTTP                                               │
│         ▼                                                    │
│  ┌──────────────┐                                           │
│  │ Memory:8081  │  ← Data storage (Mock FastAPI)           │
│  └──────────────┘                                           │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Postgres    │  │    Redis     │  │    Kafka     │     │
│  │   :5432      │  │    :6379     │  │    :9092     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Temporal    │  │   Qdrant     │  │     OPA      │     │
│  │   :7233      │  │    :6333     │  │    :8181     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐                       │
│  │ Temporal UI  │  │  Keycloak     │                       │
│  │   :8088      │  │    :8082      │                       │
│  └──────────────┘  └──────────────┘                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Next Steps (Future Enhancements)

1. **Replace Mock Services**
   - Replace Hub/Memory with real implementations
   - Add real business logic

2. **Add Real Temporal Workflows**
   - Create actual workflow definitions
   - Test workflow execution

3. **Add Kafka Event Producers/Consumers**
   - Produce events to Kafka
   - Consume events from Kafka

4. **Add OPA Policies**
   - Real authorization policies
   - Test policy enforcement

5. **Add Keycloak Integration**
   - Configure realms and clients
   - Test authentication flows

6. **Add Database Migrations**
   - Version-controlled schema changes
   - Seed data scripts

7. **Add Monitoring**
   - Prometheus for metrics
   - Grafana for dashboards

---

## Summary

This spike successfully validates that:

✅ **Full stack can run locally** - All 10 services start and run  
✅ **Hot reload works** - Code changes apply automatically  
✅ **End-to-end journey works** - Complete flow validated  
✅ **Setup is simple** - One command to start everything  

**Folder:** `spikes/local-dev-env`

**Spike Status:** ✅ Complete

**Date Completed:** 2026-01-15
