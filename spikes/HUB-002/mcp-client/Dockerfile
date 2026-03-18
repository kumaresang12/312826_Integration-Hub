# Dockerfile for MCP Client
# This file tells Docker how to build a container image for the MCP client

# Use Python 3.12 as the base image (official Python image from Docker Hub)
FROM python:3.12-slim

# Set the working directory inside the container
# All commands will run from this directory
WORKDIR /app

# Copy the requirements file first
# This allows Docker to cache the dependency installation step
# (Docker caches each layer, so if requirements.txt doesn't change,
#  it won't reinstall dependencies)
COPY requirements.txt .

# Install Python dependencies
# --no-cache-dir reduces image size by not storing pip cache
RUN pip install --no-cache-dir -r requirements.txt

# Copy the client code
COPY canvas.py .

# Set the default command (can be overridden in docker-compose or when running)
# This will show usage if no arguments are provided
CMD ["python", "canvas.py"]
