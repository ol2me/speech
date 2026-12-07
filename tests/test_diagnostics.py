from fastapi.testclient import TestClient
from app import app

def test_cloud_diagnostics_blocked(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", False)
    assert TestClient(app).get("/api/diagnostics").status_code == 404

def test_diagnostics_no_paths_or_logs(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED", True)
    monkeypatch.setattr("local_models.inventory",lambda folder:{"models":[],"free_bytes":123,"job":{"state":"error","message":"private path"}})
    client=TestClient(app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",12345))
    response=client.get("/api/diagnostics",headers={"X-Speech-Local-Save":"1"})
    assert response.status_code==200
    assert response.json()["free_bytes"]==123
    assert "private path" not in response.text
