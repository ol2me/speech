from pathlib import Path
from html.parser import HTMLParser

class Layout(HTMLParser):
    def __init__(self):
        super().__init__()
        self.studio = False
        self.inside = set()
        self.outside = set()
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "dialog" and attrs.get("id") == "studio-dialog":
            self.studio = True
        if "id" in attrs:
            (self.inside if self.studio else self.outside).add(attrs["id"])
    def handle_endtag(self, tag):
        if tag == "dialog":
            self.studio = False

def test_studio_dialog():
    layout = Layout()
    layout.feed((Path(__file__).resolve().parents[1] / "public/index.html").read_text(encoding="utf-8"))
    assert {"speech-style", "sample-rate", "paragraph-pause", "dictionary", "reset-studio", "studio-done"} <= layout.inside
    assert {"studio-open", "preview-paragraph", "regenerate-paragraph", "text-input"} <= layout.outside
    assert not layout.inside.intersection(layout.outside)
