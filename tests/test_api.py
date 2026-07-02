from fastapi.testclient import TestClient

from app.main import app


def test_read_root():
    client = TestClient(app)
    r = client.get("/api/v1/")
    assert r.status_code == 200
    assert r.json() == {"message": "Welcome to Sportify API"}
