import local_models
from app import app
from fastapi.testclient import TestClient

def test_inventory(monkeypatch,tmp_path):
    monkeypatch.setattr(local_models,"missing",lambda engine: [])
    (tmp_path/"v5_6_ru.pt").write_bytes(b"model")
    result=local_models.inventory(tmp_path)
    assert result["models"][0]["ready"]
    assert not result["models"][1]["ready"]

def test_cloud_block(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED",False)
    client=TestClient(app)
    assert client.get("/api/models").status_code==404
    assert client.post("/api/models/silero/install").status_code==404

def test_unknown_model(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED",True)
    client=TestClient(app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",12345))
    assert client.post("/api/models/unknown/install",headers={"X-Speech-Local-Save":"1"}).status_code==404
