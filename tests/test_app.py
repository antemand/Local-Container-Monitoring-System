from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from main import app

client = TestClient(app)

def test_index():
    r = client.get("/")
    assert r.status_code == 200
    assert "Local Monitoring App" in r.text

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

def test_hello():
    r = client.get("/hello")
    assert r.status_code == 200
    assert "message" in r.json()

def test_predict():
    r = client.post("/predict", json={"text": "This is a great application"})
    assert r.status_code == 200
    data = r.json()
    assert data["sentiment"] == "positive"
    assert data["characters"] == 27
    assert data["method"] == "Local rule-based sentiment classification"

def test_error():
    r = client.get("/error")
    assert r.status_code == 500
