from pathlib import Path
import re
import local_updates

def test_version_consistency():
    root = Path(__file__).resolve().parents[1]
    version = (root / "VERSION").read_text().strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+-beta", version)
    assert local_updates.VERSION == version.replace("-", " ")
    assert "Speech " + local_updates.VERSION in (root / "public/index.html").read_text(encoding="utf-8")
