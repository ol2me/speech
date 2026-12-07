from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_pwa_assets():
    for url in (
        "/", "/app.js", "/theme.js", "/styles.css", "/manifest.webmanifest",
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
            assert voice == "ru-RU-DmitryNeural"
            assert rate == "+10%"

        async def stream(self):
            yield {"type": "audio", "data": b"ID3audio"}

    monkeypatch.setattr("app.edge_tts.Communicate", FakeCommunicate)
    response = client.post("/api/tts", json={"text": "Hello", "rate": 10})
    assert response.status_code == 200
    assert response.content == b"ID3audio"
    assert response.headers["content-type"] == "audio/mpeg"


def test_synthesis_retries_then_succeeds(monkeypatch):
    attempts = []

    class FlakyCommunicate:
        def __init__(self, text, voice, rate):
            attempts.append(1)

        async def stream(self):
            if len(attempts) < 3:
                raise RuntimeError("intermittent upstream failure")
            yield {"type": "audio", "data": b"ID3recovered"}

    async def instant_sleep(_):
        return None

    monkeypatch.setattr("app.edge_tts.Communicate", FlakyCommunicate)
    monkeypatch.setattr("app.asyncio.sleep", instant_sleep)
    response = client.post("/api/tts", json={"text": "Hello"})
    assert response.status_code == 200
    assert response.content == b"ID3recovered"
    assert len(attempts) == 3


def test_synthesis_failure_returns_http_502(monkeypatch):
    attempts = []

    class BrokenCommunicate:
        def __init__(self, text, voice, rate):
            attempts.append(1)

        async def stream(self):
            raise RuntimeError("upstream failure")
            yield

    async def instant_sleep(_):
        return None

    monkeypatch.setattr("app.edge_tts.Communicate", BrokenCommunicate)
    monkeypatch.setattr("app.asyncio.sleep", instant_sleep)
    response = client.post("/api/tts", json={"text": "Hello"})
    assert response.status_code == 502
    assert "Microsoft Edge TTS" in response.json()["detail"]
    assert len(attempts) == 3


def test_local_piper_disabled_by_default():
    response = client.get("/api/engines")
    assert response.status_code == 200
    assert response.json()["edge"] is True
    assert isinstance(response.json()["piper"], bool)


def test_piper_route_disabled_without_model(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    response = client.post("/api/piper", json={"text": "Привет", "voice": "piper:ru"})
    assert response.status_code == 404


def test_audio_cache_script_is_served():
    response = client.get("/audio-cache.js")
    assert response.status_code == 200
    assert "application/javascript" in response.headers["content-type"]
    assert "SpeechAudioCache" in response.text


def test_local_save_disabled(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    assert client.post("/api/save-local?filename=20261207-Test%20file.mp3", content=b"ID3").status_code == 404


def test_save_local_filename_and_collision(monkeypatch, tmp_path):
    from app import save_local_mp3
    monkeypatch.setattr("app.LOCAL_SAVE_DIR", tmp_path)
    monkeypatch.setattr("local_library.CONFIG", tmp_path / "config.json")
    name = "20261207-Привет мир.mp3"
    first = save_local_mp3(name, b"ID3first")
    second = save_local_mp3(name, b"ID3second")
    assert first.name == name
    assert second.name == "20261207-Привет мир (1).mp3"
    assert first.read_bytes() == b"ID3first"
    assert second.read_bytes() == b"ID3second"


def test_local_save_rejects_traversal(monkeypatch, tmp_path):
    import pytest
    from app import save_local_mp3
    monkeypatch.setattr("app.LOCAL_SAVE_DIR", tmp_path)
    with pytest.raises(ValueError):
        save_local_mp3("../outside.mp3", b"ID3")


def test_silero_disabled_on_cloud(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    assert client.get("/api/engines").json()["silero"] is False
    assert client.post("/api/silero", json={"text":"Привет", "voice":"silero:xenia"}).status_code == 404


def test_silero_model_priority(monkeypatch, tmp_path):
    from app import silero_model_path
    monkeypatch.setattr("app.SILERO_DIR", tmp_path)
    assert silero_model_path() is None
    old = tmp_path / "v5_5_ru.pt"
    old.write_bytes(b"old")
    assert silero_model_path() == old
    new = tmp_path / "v5_6_ru.pt"
    new.write_bytes(b"")
    assert silero_model_path() == old
    new.write_bytes(b"new")
    assert silero_model_path() == new
