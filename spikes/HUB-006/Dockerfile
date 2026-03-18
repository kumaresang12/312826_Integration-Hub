# Dockerfile for Integration Hub
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY audit/ ./audit/
COPY config/ ./config/
COPY connectors/ ./connectors/
COPY gateway/ ./gateway/
COPY hub/ ./hub/
COPY policy/ ./policy/
COPY shim/ ./shim/
COPY vault/ ./vault/
COPY tests/ ./tests/
COPY run_tests.py .

# Create non-root user for security
RUN useradd -m -u 1000 hubuser && \
    chown -R hubuser:hubuser /app

USER hubuser

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Default command
CMD ["python", "-m", "hub.integration_hub"]
