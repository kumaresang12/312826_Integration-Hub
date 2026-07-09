# Journey Builder API Dockerfile
FROM python:3.13-slim

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir fastmcp==3.1.1

# Copy application code
COPY . .

# Expose port (match APP_PORT in .env or default FastAPI port)
EXPOSE 8000

# Set environment variables (override in production as needed)
ENV PYTHONUNBUFFERED=1

# Start the FastAPI app using Uvicorn, wrapped with OTel zero-code auto-instrumentation.
# Set OTEL_SDK_DISABLED=true to bypass instrumentation entirely (falls back to plain uvicorn behavior).
CMD ["opentelemetry-instrument", "uvicorn", "src.reinvention_ai_integration_hub.app:app", "--host", "0.0.0.0", "--port", "8000"]
