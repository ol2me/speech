from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_pwa_assets():
    for url in ("/", "/app.js", "/styles.css", "/manifest.webmanifest",
                "/service-worker.js", "/icon.svg", "/icon-192.png", "/icon-512.png"):
        assert client.get(url).status_code == 200, url

def test_restricted_files():
    assert client.get("/app.py").status_code == 404
    assert client.get("/requirements.txt").status_code == 404

def test_synthesis_validation():
    assert client.post("/api/tts", json={"text": ""}).status_code == 422
    assert client.post("/api/tts", json={"text": "a" * 2501}).status_code == 422
    assert client.post("/api/tts", json={"text": "test", "voice": "invalid"}).status_code == 422
    assert client.post("/api/tts", json={"text": "test", "rate": 99}).status_code == 422
