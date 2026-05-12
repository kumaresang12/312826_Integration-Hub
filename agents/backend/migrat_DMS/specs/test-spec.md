# Test Spec

## Test Strategy

This is a web server application with HTTP endpoints. Tests will use **pytest** as the test runner with **pytest-asyncio** for async support and **httpx** for HTTP client testing. The test suite includes:

1. **Unit tests** for individual services and utilities
2. **Integration tests** for API endpoints using FastAPI TestClient
3. **Smoke tests** to verify the application starts and responds

Test files are organized in a `tests/` directory mirroring the application structure.

## Unit Tests

### `utils/image_utils.py`

#### Function: `decode_base64_image`
- Input: Valid base64 string "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==" (1x1 red pixel PNG)
- Expected output: numpy array with shape (1, 1, 3) and dtype uint8
- Edge case: Invalid base64 string should raise ValueError

#### Function: `encode_image_to_base64`
- Input: numpy array with shape (100, 100, 3) filled with zeros
- Expected output: string starting with valid base64 characters
- Edge case: Empty array should raise ValueError

#### Function: `validate_image`
- Input: numpy array with shape (100, 100, 3)
- Expected output: True
- Edge case: Array with shape (100, 100) (grayscale) should return False
- Edge case: None input should return False

#### Function: `draw_face_box`
- Input: numpy array (100, 100, 3), location tuple (10, 90, 90, 10), label "Test"
- Expected output: numpy array with same shape, modified pixels at box edges
- Edge case: Location outside image bounds should not crash

### `storage/driver_storage.py`

#### Method: `save_driver`
- Input: DriverProfile with driver_id="test_001", driver_name="John Doe", face_encoding=[0.1]*128, enrolled_at="2024-01-01T00:00:00"
- Expected output: True
- Edge case: Invalid storage path should return False

#### Method: `get_driver`
- Input: driver_id="test_001" (after saving)
- Expected output: DriverProfile object with matching driver_id and driver_name
- Edge case: Non-existent driver_id should return None

#### Method: `get_all_drivers`
- Input: None (after saving 3 drivers)
- Expected output: List of 3 DriverProfile objects
- Edge case: Empty storage should return empty list

#### Method: `delete_driver`
- Input: driver_id="test_001" (existing driver)
- Expected output: True
- Edge case: Non-existent driver_id should return False

#### Method: `driver_exists`
- Input: driver_id="test_001" (existing driver)
- Expected output: True
- Edge case: Non-existent driver_id should return False

### `services/face_detection.py`

#### Method: `detect_faces`
- Input: numpy array (480, 640, 3) containing a synthetic face (circle with two dots for eyes)
- Expected output: List with at least 0 FaceLocation objects (synthetic face may not be detected)
- Edge case: Empty image (all zeros) should return empty list
- Edge case: Invalid image shape should raise ValueError

#### Method: `annotate_image`
- Input: numpy array (100, 100, 3), list of one FaceLocation(top=10, right=90, bottom=90, left=10, confidence=0.95)
- Expected output: numpy array with same shape, green rectangle drawn
- Edge case: Empty face list should return original image unchanged

### `services/face_recognition.py`

#### Method: `encode_face`
- Input: numpy array (480, 640, 3) containing a synthetic face
- Expected output: None or list of 128 floats (depends on face detection success)
- Edge case: Image with no faces should return None

#### Method: `recognize_faces`
- Input: numpy array (480, 640, 3) with enrolled driver face
- Expected output: List of FaceMatch objects (may be empty if face not detected)
- Edge case: Image with no faces should return empty list

#### Method: `_match_encoding`
- Input: List of 128 floats (face encoding)
- Expected output: None or tuple (driver_id, driver_name, confidence)
- Edge case: Encoding with no match should return None

## Integration / Smoke Tests

### `GET /health`
- Method: GET
- Path: `/health`
- Request body: none
- Expected status code: 200
- Expected response field: `{"status": "healthy", "version": "1.0.0"}`

### `POST /api/v1/detect` (valid image)
- Method: POST
- Path: `/api/v1/detect`
- Request body: `{"image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "return_image": false}`
- Expected status code: 200
- Expected response field: `{"faces": [], "face_count": 0}` (1x1 image has no detectable faces)

### `POST /api/v1/detect` (invalid base64)
- Method: POST
- Path: `/api/v1/detect`
- Request body: `{"image": "invalid_base64!!!", "return_image": false}`
- Expected status code: 400
- Expected response field: `{"detail": "string"}` (error message about invalid image)

### `POST /api/v1/enroll` (valid enrollment)
- Method: POST
- Path: `/api/v1/enroll`
- Request body: `{"driver_id": "test_driver_001", "driver_name": "Test Driver", "image": "<valid_base64_with_face>"}`
- Expected status code: 200
- Expected response field: `{"success": true, "driver_id": "test_driver_001", "driver_name": "Test Driver"}`

### `POST /api/v1/enroll` (duplicate driver)
- Method: POST
- Path: `/api/v1/enroll`
- Request body: `{"driver_id": "test_driver_001", "driver_name": "Test Driver", "image": "<valid_base64_with_face>"}`
- Expected status code: 400
- Expected response field: `{"detail": "Driver with ID test_driver_001 already exists"}`

### `POST /api/v1/enroll` (no face detected)
- Method: POST
- Path: `/api/v1/enroll`
- Request body: `{"driver_id": "test_driver_002", "driver_name": "Test Driver 2", "image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="}`
- Expected status code: 400
- Expected response field: `{"detail": "No face detected in the image"}`

### `GET /api/v1/drivers` (empty database)
- Method: GET
- Path: `/api/v1/drivers`
- Request body: none
- Expected status code: 200
- Expected response field: `{"drivers": [], "total": 0}`

### `GET /api/v1/drivers` (with enrolled drivers)
- Method: GET
- Path: `/api/v1/drivers`
- Request body: none
- Expected status code: 200
- Expected response field: `{"drivers": [{"driver_id": "string", "driver_name": "string", "enrolled_at": "string"}], "total": 1}` (after enrolling one driver)

### `DELETE /api/v1/drivers/{driver_id}` (existing driver)
- Method: DELETE
- Path: `/api/v1/drivers/test_driver_001`
- Request body: none
- Expected status code: 200
- Expected response field: `{"success": true, "message": "Driver test_driver_001 deleted successfully"}`

### `DELETE /api/v1/drivers/{driver_id}` (non-existent driver)
- Method: DELETE
- Path: `/api/v1/drivers/nonexistent_driver`
- Request body: none
- Expected status code: 404
- Expected response field: `{"detail": "Driver with ID nonexistent_driver not found"}`

### `POST /api/v1/recognize` (no enrolled drivers)
- Method: POST
- Path: `/api/v1/recognize`
- Request body: `{"image": "<valid_base64_with_face>", "return_image": false}`
- Expected status code: 200
- Expected response field: `{"matches": [], "unknown_faces": 1}` (assuming one face detected)

### `POST /api/v1/recognize` (with enrolled driver)
- Method: POST
- Path: `/api/v1/recognize`
- Request body: `{"image": "<same_base64_as_enrolled>", "return_image": false}`
- Expected status code: 200
- Expected response field: `{"matches": [{"driver_id": "test_driver_001", "confidence": "float"}], "unknown_faces": 0}`

## Test Fixtures

Create a `tests/conftest.py` file with shared fixtures:

### Fixture: `test_storage_path`
- Purpose: Provide temporary directory for test storage
- Implementation: Use `tempfile.mkdtemp()`, yield path, cleanup after test

### Fixture: `sample_image`
- Purpose: Provide a valid test image as numpy array
- Implementation: Create 480x640x3 numpy array with synthetic face pattern

### Fixture: `sample_base64_image`
- Purpose: Provide base64 encoded test image
- Implementation: Encode sample_image to base64 string

### Fixture: `test_driver_profile`
- Purpose: Provide a sample DriverProfile for testing
- Implementation: Return DriverProfile with test data and 128-element encoding

### Fixture: `test_client`
- Purpose: Provide FastAPI TestClient for integration tests
- Implementation: Create TestClient from main.app with test configuration

## Test Execution

Run all tests:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=. --cov-report=html --cov-report=term
```

Run specific test file:
```bash
pytest tests/test_face_detection.py -v
```

Run specific test:
```bash
pytest tests/test_api.py::test_health_endpoint -v
```

## Expected Coverage

- Minimum overall coverage: 80%
- Critical paths (face detection, recognition, enrollment): 90%+
- Utility functions: 85%+
- Error handling paths: 75%+
