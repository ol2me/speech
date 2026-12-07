import hashlib
import zipfile
import pytest
import silero_download as s

def archive(path):
    with zipfile.ZipFile(path,"w") as z:
        z.writestr("test","data")

def test_fallback_and_checksum(monkeypatch,tmp_path):
    good=tmp_path/"good.pt"
    archive(good)
    monkeypatch.setattr(s,"SHA256",hashlib.sha256(good.read_bytes()).hexdigest())
    monkeypatch.setattr(s,"drive_download",lambda path,progress:path.write_bytes(b"bad"))
    monkeypatch.setattr(s,"official_download",lambda path,progress:path.write_bytes(good.read_bytes()))
    folder=tmp_path/"voices"
    s.install(folder)
    assert (folder/"v5_6_ru.pt").read_bytes()==good.read_bytes()
    assert not list(folder.glob("*.part"))

def test_bad_file_rejected(monkeypatch,tmp_path):
    monkeypatch.setattr(s,"drive_download",lambda path,progress:path.write_bytes(b"bad"))
    with pytest.raises(RuntimeError):
        s.install(tmp_path,"drive")
    assert not (tmp_path/"v5_6_ru.pt").exists()

def test_existing_file_never_overwritten(tmp_path):
    target=tmp_path/"v5_6_ru.pt"
    target.write_bytes(b"existing")
    with pytest.raises(ValueError):
        s.install(tmp_path)
    assert target.read_bytes()==b"existing"
