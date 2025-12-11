from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/research/123")
    assert response.status_code == 200
    assert response.json() == {"status": "not_found"}

def test_start_research_mock():
    # We mock the background task or just check endpoint structure
    response = client.post("/research/start", json={"topic": "Test"})
    assert response.status_code == 200
    assert "run_id" in response.json()
