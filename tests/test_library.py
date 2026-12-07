from pathlib import Path
import local_library
from fastapi.testclient import TestClient
from app import app

def test_folder_preference_and_list(monkeypatch, tmp_path):
    monkeypatch.setattr(local_library, "CONFIG", tmp_path / "config.json")
    folder = tmp_path / "audio"
    folder.mkdir()
    assert local_library.directory(tmp_path) == tmp_path
    local_library.set_directory(folder)
    assert local_library.directory(tmp_path) == folder
    (folder / "test.mp3").write_bytes(b"ID3")
    (folder / "notes.txt").write_text("ignored")
    assert [x["filename"] for x in local_library.recordings(folder)] == ["test.mp3"]

def test_cloud_library_blocked(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    client = TestClient(app)
    assert client.get("/api/library").status_code == 404
    assert client.post("/api/library/open").status_code == 404

def test_local_library_requires_header(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", True)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 12345))
    assert client.get("/api/library").status_code == 403
    assert client.get("/api/library", headers={"X-Speech-Local-Save":"1","Origin":"https://example.com"}).status_code == 403

def test_local_library_list(monkeypatch,tmp_path):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", True)
    monkeypatch.setattr("app.LOCAL_SAVE_DIR", tmp_path)
    monkeypatch.setattr(local_library,"CONFIG",tmp_path/"config.json")
    (tmp_path/"test.mp3").write_bytes(b"ID3")
    client=TestClient(app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",12345))
    response=client.get("/api/library",headers={"X-Speech-Local-Save":"1"})
    assert response.status_code==200
    assert response.json()["items"][0]["filename"]=="test.mp3"
