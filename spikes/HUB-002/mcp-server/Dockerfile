# Dockerfile for MCP Server
# This file tells Docker how to build a container image for the MCP server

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

# Copy the rest of the server code
# This includes server.py, schemas.py, session_manager.py, etc.
COPY . .

# Expose port 8126 to the host machine
# This tells Docker that the container will listen on port 8126
EXPOSE 8126

# Set the default command to run when the container starts
# This runs the MCP server
CMD ["python", "server.py", "--host", "0.0.0.0", "--port", "8126"]
