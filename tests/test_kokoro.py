from fastapi.testclient import TestClient
from app import app
import local_kokoro

def test_cloud_disabled(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    client=TestClient(app)
    assert client.get("/api/engines").json()["kokoro"] is False
    assert client.post("/api/kokoro",json={"text":"Привет","voice":"kokoro:sveta"}).status_code==404

def test_mocked_local_audio(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", True)
    monkeypatch.setattr(local_kokoro,"ready",lambda:True)
    monkeypatch.setattr(local_kokoro,"synthesize_mp3",lambda *args:b"ID3test")
    client=TestClient(app)
    assert client.get("/api/engines").json()["kokoro"]
    assert client.post("/api/kokoro",json={"text":"Привет","voice":"kokoro:sveta"}).content==b"ID3test"
