# Infrastructure Spec

## Runtime
- Language: Python 3.11
- Base image: python:3.11-slim

## Dependencies

```
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0
opencv-python-headless==4.8.1.78
face-recognition==1.3.0
dlib==19.24.2
numpy==1.26.2
Pillow==10.1.0
python-multipart==0.0.6
aiofiles==23.2.1
```

**Note:** `dlib` requires CMake and C++ compiler during installation. The Dockerfile handles these build dependencies.

## Network
- Port: 8000
- Protocol: HTTP

## Environment Variables

- Name: APP_HOST
- Purpose: Host address the application binds to
- Example: APP_HOST=0.0.0.0

- Name: APP_PORT
- Purpose: Port the application listens on
- Example: APP_PORT=8000

- Name: STORAGE_PATH
- Purpose: Directory path for storing driver profiles and face encodings
- Example: STORAGE_PATH=/app/data

- Name: DETECTION_MODEL
- Purpose: Face detection model to use (haarcascade or hog)
- Example: DETECTION_MODEL=hog

- Name: RECOGNITION_TOLERANCE
- Purpose: Face recognition matching tolerance (lower is stricter, 0.0-1.0)
- Example: RECOGNITION_TOLERANCE=0.6

- Name: LOG_LEVEL
- Purpose: Application logging level
- Example: LOG_LEVEL=INFO

## External Services

No external services required.

The application uses local file-based storage for driver profiles and face encodings. All processing happens in-memory using CPU or GPU (if available for dlib).
