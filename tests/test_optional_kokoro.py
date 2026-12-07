import local_models
import local_kokoro

def test_optional_install_dispatch(monkeypatch, tmp_path):
    called = []
    monkeypatch.setattr(local_kokoro, "install_optional", lambda progress: called.append(True))
    monkeypatch.setattr(local_models, "update", lambda **kw: None)
    local_models.install("kokoro", tmp_path)
    assert called == [True]
