"""Local-only export directory preferences and native folder actions."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Lock

CONFIG = Path.home() / ".speech" / "library.json"
_lock = Lock()

def directory(default):
    try:
        raw = json.loads(CONFIG.read_text(encoding="utf-8"))
        path = Path(raw["directory"])
        if path.is_absolute() and path.is_dir():
            return path
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return default

def set_directory(path):
    with _lock:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CONFIG.parent,
                                         delete=False) as file:
            json.dump({"directory": str(path)}, file, ensure_ascii=False)
            temporary = Path(file.name)
        try:
            os.replace(temporary, CONFIG)
        finally:
            temporary.unlink(missing_ok=True)

def choose_directory(default):
    # Run Tk in a separate process on its main thread, including on macOS.
    code = """import tkinter as tk
from tkinter import filedialog
import sys
root=tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
folder=filedialog.askdirectory(parent=root, initialdir=sys.argv[1], mustexist=True)
root.destroy()
print(folder)
"""
    result = subprocess.run([sys.executable, "-c", code, str(default)],
                            capture_output=True, encoding="utf-8", timeout=180,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, check=True)
    selected = result.stdout.strip()
    if not selected:
        return None
    path = Path(selected).resolve(strict=True)
    if not path.is_dir():
        raise ValueError("Not a directory")
    set_directory(path)
    return path

def recordings(folder):
    if not folder.is_dir():
        return []
    entries = []
    for path in folder.iterdir():
        if path.suffix.lower() != ".mp3" or path.is_symlink():
            continue
        try:
            if path.is_file():
                info = path.stat()
                entries.append({"filename": path.name, "size": info.st_size,
                                "modified": info.st_mtime})
        except OSError:
            continue
    return sorted(entries, key=lambda item: item["modified"], reverse=True)[:100]

def open_folder(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(str(folder))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])
