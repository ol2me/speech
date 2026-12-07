from pathlib import Path
from html.parser import HTMLParser

class IDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
    def handle_starttag(self, tag, attrs):
        self.ids.extend(value for key, value in attrs if key == "id")

def test_desktop_layout_unique_ids():
    root = Path(__file__).resolve().parents[1]
    parser = IDs()
    parser.feed((root / "public/index.html").read_text(encoding="utf-8"))
    assert len(parser.ids) == len(set(parser.ids))
    for name in ("editor-panel", "transport-panel", "play-button", "download-button", "studio-settings", "library-panel", "models-panel", "maintenance-panel"):
        assert name in parser.ids
