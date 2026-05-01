# Deployment Spec

## Local Run

From the `migrated/` directory:

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Or with Docker Compose (recommended):

```bash
docker compose -f migrated/docker-compose.yml up --build
```

## Dockerfile

```dockerfile
FROM python:3.11-slim

# Install system dependencies required by the agents
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    unzip \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer-cached)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Expose the API port
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker-in-Docker note
The BuilderAgent shells out to `docker compose`. To enable this inside the container, either:
1. Mount the host Docker socket: `-v /var/run/docker.sock:/var/run/docker.sock` (see docker-compose.yml below), **or**
2. Use a DinD sidecar. Option 1 is simpler for local development.

## docker-compose.yml

```yaml
services:
  construct-backend:
    build: .
    ports:
      - "8000:8000"
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      # Mount host Docker socket so BuilderAgent can run docker compose
      - /var/run/docker.sock:/var/run/docker.sock
      # Persist migrated output across restarts
      - ./migrated_output:/app/migrated
    environment:
      - OUTPUT_DIR=migrated
```

> **Note:** Create a `.env` file in the `migrated/` directory before starting. At minimum it must contain:
> ```
> ANTHROPIC_API_KEY=sk-ant-api03-...
> SERVER_API_KEY=your-secret-key
> ```

## Build Steps

1. **Install Python dependencies**
   ```bash
   cd migrated
   pip install -r requirements.txt
   ```

2. **Create `.env` file** with required environment variables (see Environment Variables in infra-spec.md).

3. **Copy skill markdown files** — the agents load skill prompts from `agents/skills/`. These must be present at runtime:
   ```bash
   # Already handled by COPY . . in Dockerfile
   # For local dev, ensure src/agents/skills/ is copied to migrated/agents/skills/
   ```

4. **Build Docker image**
   ```bash
   docker compose -f migrated/docker-compose.yml build
   ```

5. **Start the server**
   ```bash
   docker compose -f migrated/docker-compose.yml up -d
   ```

6. **Verify health**
   ```bash
   curl http://localhost:8000/health
   # Expected: {"status": "ok", "extension": "construct-migrator", ...}
   ```

## CI/CD Guidance

- **Trigger:** On push to `main` branch, or on pull request targeting `main`
- **Build command:**
  ```bash
  docker compose -f migrated/docker-compose.yml build
  ```
- **Test command:**
  ```bash
  cd migrated && python -m pytest tests/ -v --tb=short
  ```
- **Deploy command:** Manual — push the Docker image to your registry and update the deployment:
  ```bash
  docker build -t construct-backend:latest migrated/
  docker push your-registry/construct-backend:latest
  # Then update your deployment (Kubernetes, ECS, Fly.io, etc.)
  ```

### Required CI secrets
- `ANTHROPIC_API_KEY` — needed for integration tests that call Claude
- `SERVER_API_KEY` — used to authenticate test requests against the running server
