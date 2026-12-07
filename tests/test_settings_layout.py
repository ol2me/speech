from pathlib import Path
from html.parser import HTMLParser

class Layout(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dialog = False
        self.inside = set()
        self.outside = set()
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "dialog" and attrs.get("id") == "settings-dialog":
            self.dialog = True
        if "id" in attrs:
            (self.inside if self.dialog else self.outside).add(attrs["id"])
    def handle_endtag(self, tag):
        if tag == "dialog":
            self.dialog = False

def test_settings_sections():
    layout = Layout()
    layout.feed((Path(__file__).resolve().parents[1] / "public/index.html").read_text(encoding="utf-8"))
    assert {"models-panel", "maintenance-panel", "updates-panel", "settings-close"} <= layout.inside
    assert {"settings-open", "appearance", "library-panel", "editor-panel"} <= layout.outside
    assert not layout.inside.intersection(layout.outside)
