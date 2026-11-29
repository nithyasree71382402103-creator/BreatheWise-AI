
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# Test 1: Backend availability
def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


# Test 2: Health endpoint
def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# Test 3: Invalid location input
def test_invalid_location():
    response = client.get("/api/locations?q=a")
    assert response.status_code == 400


# Test 4: Missing location parameter
def test_missing_location():
    response = client.get("/api/locations")
    assert response.status_code == 422


# Test 5: Missing city parameter
def test_missing_city():
    response = client.get("/api/air-quality")
    assert response.status_code == 422


# Test 6: Invalid chat request
def test_invalid_chat():
    response = client.post("/api/chat", json={})
    assert response.status_code == 422


# Test 7: Unknown API endpoint
def test_unknown_endpoint():
    response = client.get("/api/unknown")
    assert response.status_code == 404


# Test 8: Unsupported HTTP method
def test_invalid_method():
    response = client.post("/api/health")
    assert response.status_code == 405


# Test 9: API documentation
def test_api_documentation():
    response = client.get("/docs")
    assert response.status_code == 200


# Test 10: OpenAPI schema
def test_openapi_schema():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "paths" in response.json()
