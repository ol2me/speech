from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_pwa_assets():
    for url in (
        "/", "/app.js", "/styles.css", "/manifest.webmanifest",
        "/service-worker.js", "/icon.svg", "/icon-192.png", "/icon-512.png",
    ):
        assert client.get(url).status_code == 200, url


def test_restricted_files():
    assert client.get("/app.py").status_code == 404
    assert client.get("/requirements.txt").status_code == 404


def test_synthesis_validation():
    assert client.post("/api/tts", json={"text": ""}).status_code == 422
    assert client.post("/api/tts", json={"text": "a" * 2501}).status_code == 422
    assert client.post("/api/tts", json={"text": "test", "voice": "invalid"}).status_code == 422
    assert client.post("/api/tts", json={"text": "test", "rate": 99}).status_code == 422


def test_synthesis_returns_audio(monkeypatch):
    class FakeCommunicate:
        def __init__(self, text, voice, rate):
            pass

        async def stream(self):
            yield {"type": "audio", "data": b"ID3audio"}

    monkeypatch.setattr("app.edge_tts.Communicate", FakeCommunicate)
    response = client.post("/api/tts", json={"text": "Hello"})
    assert response.status_code == 200
    assert response.content == b"ID3audio"
    assert response.headers["content-type"] == "audio/mpeg"


def test_synthesis_failure_returns_http_502(monkeypatch):
    class BrokenCommunicate:
        def __init__(self, text, voice, rate):
            pass

        async def stream(self):
            raise RuntimeError("upstream failure")
            yield

    monkeypatch.setattr("app.edge_tts.Communicate", BrokenCommunicate)
    response = client.post("/api/tts", json={"text": "Hello"})
    assert response.status_code == 502
    assert "Microsoft Edge TTS" in response.json()["detail"]
