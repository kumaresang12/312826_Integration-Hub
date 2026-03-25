# Integration Hub v2 API Dockerfile
FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy project metadata first for better layer caching
COPY pyproject.toml README.md ./
COPY src/ ./src/

# Install the package (uses pyproject.toml with all v2 dependencies)
RUN pip install --no-cache-dir .

EXPOSE 8000

ENV PYTHONUNBUFFERED=1


CMD ["uvicorn", "integration_hub.v2.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
