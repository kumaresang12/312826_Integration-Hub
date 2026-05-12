# Deployment Spec

## Local Run

From the `migrated/` directory:

```bash
pip install -r requirements.txt
python main.py
```

Or using uvicorn directly:

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Dockerfile

```dockerfile
FROM python:3.11-slim as builder

# Install build dependencies for dlib and OpenCV
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    libgtk-3-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Final stage
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    libopenblas0 \
    liblapack3 \
    libgtk-3-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy application code
COPY . .

# Create data directory for storage
RUN mkdir -p /app/data

# Set environment variables
ENV APP_HOST=0.0.0.0
ENV APP_PORT=8000
ENV STORAGE_PATH=/app/data
ENV DETECTION_MODEL=hog
ENV RECOGNITION_TOLERANCE=0.6
ENV LOG_LEVEL=INFO
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run the application
CMD ["python", "main.py"]
```

## docker-compose.yml

```yaml
version: '3.8'

services:
  driver-monitor:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: driver-monitoring-app
    ports:
      - "8000:8000"
    environment:
      - APP_HOST=0.0.0.0
      - APP_PORT=8000
      - STORAGE_PATH=/app/data
      - DETECTION_MODEL=hog
      - RECOGNITION_TOLERANCE=0.6
      - LOG_LEVEL=INFO
    volumes:
      - driver-data:/app/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health')"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

volumes:
  driver-data:
    driver: local
```

## Build Steps

1. **Install system dependencies** (if running locally without Docker):
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install -y build-essential cmake libopenblas-dev liblapack-dev
   
   # macOS
   brew install cmake openblas lapack
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   Note: This step takes 5-10 minutes due to dlib compilation.

3. **Create storage directory**:
   ```bash
   mkdir -p data
   ```

4. **Set environment variables** (optional, defaults are provided):
   ```bash
   export STORAGE_PATH=./data
   export DETECTION_MODEL=hog
   export RECOGNITION_TOLERANCE=0.6
   ```

5. **Run the application**:
   ```bash
   python main.py
   ```

## CI/CD Guidance

### Trigger
- On push to `main` branch
- On pull request to `main` branch

### Build Command
```bash
docker build -t driver-monitoring:latest .
```

### Test Command
```bash
# Install dependencies
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/ -v --tb=short

# Run with coverage
pytest tests/ --cov=. --cov-report=html --cov-report=term
```

### Deploy Command

**For Docker Registry:**
```bash
docker tag driver-monitoring:latest registry.example.com/driver-monitoring:latest
docker push registry.example.com/driver-monitoring:latest
```

**For Cloud Run (GCP):**
```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/driver-monitoring
gcloud run deploy driver-monitoring --image gcr.io/PROJECT_ID/driver-monitoring --platform managed
```

**For AWS ECS:**
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com
docker tag driver-monitoring:latest ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/driver-monitoring:latest
docker push ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/driver-monitoring:latest
```

### Pipeline Example (.github/workflows/deploy.yml)

```yaml
name: Build and Deploy

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio httpx
      - name: Run tests
        run: pytest tests/ -v

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.event_name == 'push'
    steps:
      - uses: actions/checkout@v3
      - name: Build Docker image
        run: docker build -t driver-monitoring:latest .
      - name: Push to registry
        run: |
          echo "${{ secrets.REGISTRY_PASSWORD }}" | docker login -u "${{ secrets.REGISTRY_USERNAME }}" --password-stdin
          docker tag driver-monitoring:latest registry.example.com/driver-monitoring:${{ github.sha }}
          docker push registry.example.com/driver-monitoring:${{ github.sha }}
```
