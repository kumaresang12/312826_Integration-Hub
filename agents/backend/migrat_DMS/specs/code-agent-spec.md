# Code Generation Spec

## Dependency Map

- `main.py` → imports → `config.py` (imports: Settings)
- `main.py` → imports → `models/responses.py` (imports: HealthResponse, DetectionResponse, RecognitionResponse, EnrollmentResponse, DriverListResponse)
- `main.py` → imports → `models/requests.py` (imports: DetectRequest, RecognizeRequest, EnrollRequest)
- `main.py` → imports → `services/face_detection.py` (imports: FaceDetectionService)
- `main.py` → imports → `services/face_recognition.py` (imports: FaceRecognitionService)
- `main.py` → imports → `storage/driver_storage.py` (imports: DriverStorage)
- `services/face_detection.py` → imports → `config.py` (imports: Settings)
- `services/face_detection.py` → imports → `models/domain.py` (imports: FaceLocation)
- `services/face_recognition.py` → imports → `config.py` (imports: Settings)
- `services/face_recognition.py` → imports → `models/domain.py` (imports: FaceLocation, FaceMatch, DriverProfile)
- `services/face_recognition.py` → imports → `storage/driver_storage.py` (imports: DriverStorage)
- `storage/driver_storage.py` → imports → `config.py` (imports: Settings)
- `storage/driver_storage.py` → imports → `models/domain.py` (imports: DriverProfile)
- `utils/image_utils.py` → no internal dependencies
- `models/requests.py` → no internal dependencies
- `models/responses.py` → imports → `models/domain.py` (imports: FaceLocation, FaceMatch)
- `models/domain.py` → no internal dependencies
- `config.py` → no internal dependencies

## Creation Order

1. `config.py` — Configuration settings, no dependencies
2. `models/domain.py` — Domain models, no dependencies
3. `models/requests.py` — Request models, no dependencies
4. `models/responses.py` — Response models, depends on domain models
5. `utils/image_utils.py` — Image utilities, no internal dependencies
6. `storage/driver_storage.py` — Storage layer, depends on config and domain models
7. `services/face_detection.py` — Detection service, depends on config and domain models
8. `services/face_recognition.py` — Recognition service, depends on config, domain models, and storage
9. `main.py` — FastAPI application, depends on all other modules

## API Contracts

### `GET /health` (defined in `main.py`)
- Request body: none
- Response fields: `{"status": "string", "version": "string"}`
- Description: Health check endpoint to verify service is running

### `POST /api/v1/detect` (defined in `main.py`)
- Request body: `{"image": "string (base64)", "return_image": "boolean (optional)"}`
- Response fields: `{"faces": [{"top": "integer", "right": "integer", "bottom": "integer", "left": "integer", "confidence": "float"}], "face_count": "integer", "annotated_image": "string (base64, optional)"}`
- Description: Detect faces in an image and return bounding box coordinates

### `POST /api/v1/recognize` (defined in `main.py`)
- Request body: `{"image": "string (base64)", "return_image": "boolean (optional)"}`
- Response fields: `{"matches": [{"driver_id": "string", "driver_name": "string", "confidence": "float", "location": {"top": "integer", "right": "integer", "bottom": "integer", "left": "integer"}}], "unknown_faces": "integer", "annotated_image": "string (base64, optional)"}`
- Description: Recognize enrolled drivers in an image

### `POST /api/v1/enroll` (defined in `main.py`)
- Request body: `{"driver_id": "string", "driver_name": "string", "image": "string (base64)"}`
- Response fields: `{"success": "boolean", "message": "string", "driver_id": "string", "driver_name": "string"}`
- Description: Enroll a new driver by capturing their face encoding

### `GET /api/v1/drivers` (defined in `main.py`)
- Request body: none
- Response fields: `{"drivers": [{"driver_id": "string", "driver_name": "string", "enrolled_at": "string"}], "total": "integer"}`
- Description: List all enrolled drivers

### `DELETE /api/v1/drivers/{driver_id}` (defined in `main.py`)
- Request body: none
- Response fields: `{"success": "boolean", "message": "string"}`
- Description: Remove an enrolled driver from the system

## Data Models

### `FaceLocation`
- top: int — Top pixel coordinate of face bounding box
- right: int — Right pixel coordinate of face bounding box
- bottom: int — Bottom pixel coordinate of face bounding box
- left: int — Left pixel coordinate of face bounding box
- confidence: float — Detection confidence score (0.0-1.0)
- Relationships: Used in FaceMatch

### `FaceMatch`
- driver_id: str — Unique identifier for the driver
- driver_name: str — Human-readable name of the driver
- confidence: float — Recognition confidence score (0.0-1.0, inverted from distance)
- location: FaceLocation — Bounding box of the matched face
- Relationships: Contains FaceLocation

### `DriverProfile`
- driver_id: str — Unique identifier for the driver
- driver_name: str — Human-readable name of the driver
- face_encoding: list[float] — 128-dimensional face encoding vector
- enrolled_at: str — ISO 8601 timestamp of enrollment
- Relationships: Stored in DriverStorage

## File Specs

### `migrated/config.py`
- Module name: config
- Purpose: Application configuration using pydantic-settings
- Classes:
  - `Settings` — Application settings loaded from environment variables
- Methods / functions:
  - `__init__()` — Initialize settings from environment
- Imports required:
  - `from pydantic_settings import BaseSettings`
  - `from pydantic import Field`
  - `from typing import Literal`
- Cross-file references: None (base configuration module)
- Implementation notes:
  - Define `app_host: str = Field(default="0.0.0.0")`
  - Define `app_port: int = Field(default=8000)`
  - Define `storage_path: str = Field(default="./data")`
  - Define `detection_model: Literal["haarcascade", "hog"] = Field(default="hog")`
  - Define `recognition_tolerance: float = Field(default=0.6, ge=0.0, le=1.0)`
  - Define `log_level: str = Field(default="INFO")`
  - Use `model_config = {"env_file": ".env", "case_sensitive": False}`
  - Create a global instance: `settings = Settings()`

### `migrated/models/domain.py`
- Module name: models.domain
- Purpose: Core domain models for face detection and recognition
- Classes:
  - `FaceLocation` — Represents a face bounding box with confidence
  - `FaceMatch` — Represents a recognized face with driver information
  - `DriverProfile` — Represents an enrolled driver with face encoding
- Methods / functions: None (data classes only)
- Imports required:
  - `from pydantic import BaseModel, Field`
  - `from typing import List`
- Cross-file references: None (base domain models)
- Implementation notes:
  - `FaceLocation` fields: `top: int`, `right: int`, `bottom: int`, `left: int`, `confidence: float = Field(ge=0.0, le=1.0)`
  - `FaceMatch` fields: `driver_id: str`, `driver_name: str`, `confidence: float = Field(ge=0.0, le=1.0)`, `location: FaceLocation`
  - `DriverProfile` fields: `driver_id: str`, `driver_name: str`, `face_encoding: List[float]`, `enrolled_at: str`

### `migrated/models/requests.py`
- Module name: models.requests
- Purpose: Request models for API endpoints
- Classes:
  - `DetectRequest` — Request body for face detection
  - `RecognizeRequest` — Request body for face recognition
  - `EnrollRequest` — Request body for driver enrollment
- Methods / functions: None (data classes only)
- Imports required:
  - `from pydantic import BaseModel, Field`
- Cross-file references: None
- Implementation notes:
  - `DetectRequest` fields: `image: str = Field(description="Base64 encoded image")`, `return_image: bool = Field(default=False, description="Return annotated image")`
  - `RecognizeRequest` fields: `image: str = Field(description="Base64 encoded image")`, `return_image: bool = Field(default=False, description="Return annotated image")`
  - `EnrollRequest` fields: `driver_id: str = Field(description="Unique driver identifier")`, `driver_name: str = Field(description="Driver name")`, `image: str = Field(description="Base64 encoded image")`

### `migrated/models/responses.py`
- Module name: models.responses
- Purpose: Response models for API endpoints
- Classes:
  - `HealthResponse` — Health check response
  - `DetectionResponse` — Face detection response
  - `RecognitionResponse` — Face recognition response
  - `EnrollmentResponse` — Driver enrollment response
  - `DriverListResponse` — List of enrolled drivers response
  - `DeleteResponse` — Driver deletion response
- Methods / functions: None (data classes only)
- Imports required:
  - `from pydantic import BaseModel, Field`
  - `from typing import List, Optional`
  - `from models.domain import FaceLocation, FaceMatch`
- Cross-file references:
  - imports `FaceLocation` from `migrated/models/domain.py`
  - imports `FaceMatch` from `migrated/models/domain.py`
- Implementation notes:
  - `HealthResponse` fields: `status: str`, `version: str`
  - `DetectionResponse` fields: `faces: List[FaceLocation]`, `face_count: int`, `annotated_image: Optional[str] = None`
  - `RecognitionResponse` fields: `matches: List[FaceMatch]`, `unknown_faces: int`, `annotated_image: Optional[str] = None`
  - `EnrollmentResponse` fields: `success: bool`, `message: str`, `driver_id: str`, `driver_name: str`
  - `DriverListResponse` fields: `drivers: List[dict]`, `total: int` (dict contains driver_id, driver_name, enrolled_at)
  - `DeleteResponse` fields: `success: bool`, `message: str`

### `migrated/utils/image_utils.py`
- Module name: utils.image_utils
- Purpose: Image processing utilities for base64 conversion and validation
- Classes: None
- Methods / functions:
  - `decode_base64_image(base64_string: str) -> np.ndarray` — Decode base64 string to numpy array (RGB)
  - `encode_image_to_base64(image: np.ndarray) -> str` — Encode numpy array to base64 string
  - `draw_face_box(image: np.ndarray, location: tuple, label: str = None, color: tuple = (0, 255, 0)) -> np.ndarray` — Draw bounding box on image
  - `validate_image(image: np.ndarray) -> bool` — Check if image is valid and has correct shape
- Imports required:
  - `import base64`
  - `import numpy as np`
  - `from PIL import Image`
  - `import io`
  - `import cv2`
- Cross-file references: None
- Implementation notes:
  - `decode_base64_image`: Remove data URL prefix if present, decode base64, convert to PIL Image, convert to RGB numpy array
  - `encode_image_to_base64`: Convert numpy array to PIL Image, save to BytesIO as JPEG, encode to base64
  - `draw_face_box`: Use cv2.rectangle and cv2.putText to annotate image, handle label positioning
  - `validate_image`: Check image is not None, has 3 dimensions, and valid shape

### `migrated/storage/driver_storage.py`
- Module name: storage.driver_storage
- Purpose: Persistent storage for driver profiles and face encodings
- Classes:
  - `DriverStorage` — Manages driver profile persistence using JSON files
- Methods / functions:
  - `__init__(storage_path: str)` — Initialize storage with directory path
  - `save_driver(profile: DriverProfile) -> bool` — Save driver profile to disk
  - `get_driver(driver_id: str) -> Optional[DriverProfile]` — Retrieve driver profile by ID
  - `get_all_drivers() -> List[DriverProfile]` — Retrieve all enrolled drivers
  - `delete_driver(driver_id: str) -> bool` — Remove driver profile from storage
  - `driver_exists(driver_id: str) -> bool` — Check if driver is enrolled
  - `_get_driver_file_path(driver_id: str) -> str` — Get file path for driver profile
- Imports required:
  - `import json`
  - `import os`
  - `from typing import List, Optional`
  - `from models.domain import DriverProfile`
  - `from config import Settings`
- Cross-file references:
  - imports `DriverProfile` from `migrated/models/domain.py`
  - imports `Settings` from `migrated/config.py`
- Implementation notes:
  - Create storage directory if it doesn't exist in `__init__`
  - Store each driver as `{storage_path}/{driver_id}.json`
  - Serialize face_encoding list to JSON array
  - Handle file I/O errors gracefully with try/except
  - Return False on save/delete failures, True on success

### `migrated/services/face_detection.py`
- Module name: services.face_detection
- Purpose: Face detection using OpenCV with multiple detection methods
- Classes:
  - `FaceDetectionService` — Detects faces in images using Haar Cascade or HOG
- Methods / functions:
  - `__init__(detection_model: str = "hog")` — Initialize with detection model choice
  - `detect_faces(image: np.ndarray) -> List[FaceLocation]` — Detect all faces in image
  - `_detect_with_haarcascade(image: np.ndarray) -> List[tuple]` — Detect using Haar Cascade
  - `_detect_with_hog(image: np.ndarray) -> List[tuple]` — Detect using HOG (via face_recognition library)
  - `annotate_image(image: np.ndarray, faces: List[FaceLocation]) -> np.ndarray` — Draw bounding boxes on image
- Imports required:
  - `import cv2`
  - `import numpy as np`
  - `import face_recognition`
  - `from typing import List`
  - `from models.domain import FaceLocation`
  - `from config import Settings`
- Cross-file references:
  - imports `FaceLocation` from `migrated/models/domain.py`
  - imports `Settings` from `migrated/config.py`
- Implementation notes:
  - For Haar Cascade: Use `cv2.CascadeClassifier` with `haarcascade_frontalface_default.xml`
  - For HOG: Use `face_recognition.face_locations(image, model="hog")`
  - Return list of `FaceLocation` objects with coordinates and confidence
  - Haar Cascade confidence is always 1.0 (binary detection)
  - Convert face_recognition format (top, right, bottom, left) to FaceLocation
  - `annotate_image` uses cv2.rectangle with green color (0, 255, 0)

### `migrated/services/face_recognition.py`
- Module name: services.face_recognition
- Purpose: Face recognition and matching against enrolled drivers
- Classes:
  - `FaceRecognitionService` — Recognizes faces and matches against driver database
- Methods / functions:
  - `__init__(storage: DriverStorage, tolerance: float = 0.6)` — Initialize with storage and tolerance
  - `encode_face(image: np.ndarray) -> Optional[List[float]]` — Generate 128-d face encoding
  - `recognize_faces(image: np.ndarray) -> List[FaceMatch]` — Recognize all faces in image
  - `_match_encoding(encoding: List[float]) -> Optional[tuple]` — Match encoding against database
  - `annotate_image(image: np.ndarray, matches: List[FaceMatch], unknown_count: int) -> np.ndarray` — Draw labeled boxes
- Imports required:
  - `import face_recognition`
  - `import numpy as np`
  - `from typing import List, Optional, Tuple`
  - `from models.domain import FaceLocation, FaceMatch, DriverProfile`
  - `from storage.driver_storage import DriverStorage`
  - `from config import Settings`
- Cross-file references:
  - imports `FaceLocation`, `FaceMatch`, `DriverProfile` from `migrated/models/domain.py`
  - imports `DriverStorage` from `migrated/storage/driver_storage.py`
  - imports `Settings` from `migrated/config.py`
- Implementation notes:
  - Use `face_recognition.face_encodings(image)` to generate encodings
  - Use `face_recognition.face_locations(image)` to get face positions
  - Use `face_recognition.compare_faces()` and `face_recognition.face_distance()` for matching
  - Convert distance to confidence: `confidence = 1.0 - distance`
  - Only return matches where distance <= tolerance
  - `annotate_image` draws green boxes for matches with driver name, red boxes for unknown faces
  - Return empty list if no faces detected

### `migrated/main.py`
- Module name: main
- Purpose: FastAPI application entry point with all API routes
- Classes: None
- Methods / functions:
  - `lifespan(app: FastAPI)` — Async context manager for startup/shutdown
  - `health() -> HealthResponse` — GET /health endpoint
  - `detect_faces(request: DetectRequest) -> DetectionResponse` — POST /api/v1/detect endpoint
  - `recognize_faces(request: RecognizeRequest) -> RecognitionResponse` — POST /api/v1/recognize endpoint
  - `enroll_driver(request: EnrollRequest) -> EnrollmentResponse` — POST /api/v1/enroll endpoint
  - `list_drivers() -> DriverListResponse` — GET /api/v1/drivers endpoint
  - `delete_driver(driver_id: str) -> DeleteResponse` — DELETE /api/v1/drivers/{driver_id} endpoint
- Imports required:
  - `from fastapi import FastAPI, HTTPException, status`
  - `from fastapi.middleware.cors import CORSMiddleware`
  - `from contextlib import asynccontextmanager`
  - `import uvicorn`
  - `import logging`
  - `from datetime import datetime`
  - `from config import settings`
  - `from models.requests import DetectRequest, RecognizeRequest, EnrollRequest`
  - `from models.responses import HealthResponse, DetectionResponse, RecognitionResponse, EnrollmentResponse, DriverListResponse, DeleteResponse`
  - `from services.face_detection import FaceDetectionService`
  - `from services.face_recognition import FaceRecognitionService`
  - `from storage.driver_storage import DriverStorage`
  - `from utils.image_utils import decode_base64_image, encode_image_to_base64`
- Cross-file references:
  - imports `settings` from `migrated/config.py`
  - imports request models from `migrated/models/requests.py`
  - imports response models from `migrated/models/responses.py`
  - imports `FaceDetectionService` from `migrated/services/face_detection.py`
  - imports `FaceRecognitionService` from `migrated/services/face_recognition.py`
  - imports `DriverStorage` from `migrated/storage/driver_storage.py`
  - imports image utilities from `migrated/utils/image_utils.py`
- Implementation notes:
  - Initialize FastAPI with title="Driver Monitoring API", version="1.0.0"
  - Add CORS middleware with allow_origins=["*"]
  - In lifespan: create storage directory, initialize DriverStorage, FaceDetectionService, FaceRecognitionService
  - Store service instances in app.state
  - `/health` returns status="healthy", version="1.0.0"
  - `/api/v1/detect`: decode image, detect faces, optionally annotate and return image
  - `/api/v1/recognize`: decode image, recognize faces, return matches and unknown count
  - `/api/v1/enroll`: decode image, encode face, check for exactly one face, save to storage with ISO timestamp
  - `/api/v1/drivers`: return list of all drivers with driver_id, driver_name, enrolled_at
  - `/api/v1/drivers/{driver_id}`: delete driver, return success status
  - Handle exceptions: invalid base64, no faces detected, multiple faces in enrollment, storage errors
  - Use HTTPException with appropriate status codes (400, 404, 500)
  - In `if __name__ == "__main__"`: configure logging, run uvicorn with settings.app_host and settings.app_port

### `migrated/requirements.txt`
- Module name: N/A (dependency manifest)
- Purpose: Python package dependencies with pinned versions
- Implementation notes:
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

### `migrated/README.md`
- Module name: N/A (documentation)
- Purpose: Project documentation with setup and usage instructions
- Implementation notes:
  - Include project overview and features
  - Document API endpoints with curl examples
  - Provide setup instructions for local and Docker deployment
  - Include example base64 image encoding command
  - Document environment variables
  - Add troubleshooting section for common issues (dlib installation, memory requirements)
  - Include example responses for each endpoint
  - Add section on face recognition tolerance tuning

### `migrated/.env.example`
- Module name: N/A (environment template)
- Purpose: Example environment variables file
- Implementation notes:
  ```
  APP_HOST=0.0.0.0
  APP_PORT=8000
  STORAGE_PATH=./data
  DETECTION_MODEL=hog
  RECOGNITION_TOLERANCE=0.6
  LOG_LEVEL=INFO
  ```

### `migrated/.gitignore`
- Module name: N/A (git configuration)
- Purpose: Exclude generated files and sensitive data from version control
- Implementation notes:
  ```
  __pycache__/
  *.py[cod]
  *$py.class
  *.so
  .Python
  env/
  venv/
  ENV/
  .venv
  data/
  *.log
  .env
  .DS_Store
  .pytest_cache/
  .coverage
  htmlcov/
  ```
