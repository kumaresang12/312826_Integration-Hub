FROM python:3.12-slim

WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install Temporal SDK and Kafka dependencies
RUN pip install --no-cache-dir \
    temporalio>=1.8.0 \
    confluent-kafka[avro]>=2.3.0

# Copy application code
COPY app ./app

# Ensure __init__.py exists
RUN touch app/__init__.py 2>/dev/null || true

