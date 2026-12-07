import local_updates
from app import app
from fastapi.testclient import TestClient

def test_archive(monkeypatch,tmp_path):
    monkeypatch.setattr(local_updates,"ROOT",tmp_path)
    assert local_updates.status(True)["state"]=="archive"

def test_remote_check(monkeypatch,tmp_path):
    (tmp_path/".git").mkdir()
    monkeypatch.setattr(local_updates,"ROOT",tmp_path)
    responses={("rev-parse","HEAD"):"a"*40,("branch","--show-current"):"main",("remote","get-url","origin"):"https://github.com/ol2me/speech.git",("status","--porcelain","--untracked-files=no"):"",("ls-remote","--exit-code","origin","refs/heads/main"):"b"*40+"\trefs/heads/main"}
    monkeypatch.setattr(local_updates,"git",lambda *args:responses[args])
    assert local_updates.status(True)["state"]=="different"
    responses[("status","--porcelain","--untracked-files=no")]=" M app.py"
    assert local_updates.status(True)["state"]=="modified"

def test_cloud_blocked(monkeypatch):
    monkeypatch.setattr("app.LOCAL_PIPER_ENABLED",False)
    client=TestClient(app)
    assert client.get("/api/updates").status_code==404
    assert client.post("/api/updates/check").status_code==404
