from fastapi.testclient import TestClient
from app.main import app
from app.db.session import engine, Base

# Create tables in the test database
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to the Trust & Scoring Platform API"

def test_health_check():
    # Note: This might fail in CI if DB/Redis services are not up
    response = client.get("/api/v1/monitoring/health")
    # We expect 200 even if unhealthy, or we check the message
    assert response.status_code == 200
    assert "status" in response.json()["data"]
