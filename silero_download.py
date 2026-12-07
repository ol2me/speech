"""Fixed-source Silero v5.6 download with SHA-256 verification before installation."""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

SHA256 = "04cc9b1d08ce38bcaa9d02c488d80d3e6806d17f7eaa7c95982f36a3cbf50b2e"
OFFICIAL = "https://models.silero.ai/models/tts/ru/v5_6_ru.pt"
DRIVE = "https://drive.google.com/file/d/13v4JiEgsE5U0qVApb1Y6n_CJFa8MXNKu/view"
MAX_BYTES = 1024 * 1024 * 1024

def verify(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SHA256:
        raise ValueError("SHA-256 mismatch: file rejected")
    if not zipfile.is_zipfile(path):
        raise ValueError("Invalid PyTorch archive")

def official_download(path, progress):
    with urllib.request.urlopen(OFFICIAL, timeout=20) as response, path.open("wb") as output:
        total = int(response.headers.get("Content-Length") or 0)
        received = 0
        while True:
            chunk = response.read(256 * 1024)
            if not chunk:
                break
            received += len(chunk)
            if received > MAX_BYTES:
                raise ValueError("Model too large")
            output.write(chunk)
            progress(received=received, total=total)
        if total and total != received:
            raise ValueError("Incomplete download")

def drive_download(path, progress):
    # gdown handles Drive's large-file confirmation and cookies.
    # Install only on explicit Drive/fallback selection, not on app startup.
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "gdown>=5.2,<6"], check=True, timeout=300)
    progress(message="Google Drive: скачивание (подробный прогресс в консоли)", received=0, total=0)
    subprocess.run([sys.executable, "-m", "gdown", DRIVE, "-O", str(path)],
                   check=True, timeout=1800)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Model too large")

def choose_file():
    code = """import tkinter as tk
from tkinter import filedialog
root=tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
print(filedialog.askopenfilename(parent=root, title='Silero v5.6', filetypes=[('PyTorch model','*.pt')]))
root.destroy()
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8",
                            env={**os.environ,"PYTHONIOENCODING":"utf-8"}, timeout=180, check=True)
    if not result.stdout.strip():
        raise ValueError("Выбор файла отменён")
    return Path(result.stdout.strip())

def install(folder, source="auto", progress=lambda **kw: None, selected=None):
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / "v5_6_ru.pt"
    if dest.is_file() and dest.stat().st_size:
        verify(dest)
        return
    sources = ["drive", "official"] if source == "auto" else [source]
    errors = []
    for choice in sources:
        fd, name = tempfile.mkstemp(prefix="silero-", suffix=".part", dir=folder)
        os.close(fd)
        temp = Path(name)
        try:
            progress(message="Источник: " + choice, received=0, total=0)
            if choice == "official":
                official_download(temp, progress)
            elif choice == "drive":
                drive_download(temp, progress)
            elif choice == "manual":
                selected = selected if selected is not None else choose_file()
                if selected.stat().st_size > MAX_BYTES:
                    raise ValueError("Model too large")
                shutil.copyfile(selected, temp)
            else:
                raise ValueError("Unknown source")
            progress(message="Проверка SHA-256", received=0, total=0)
            verify(temp)
            # Never overwrite a model that appeared while downloading.
            if dest.exists() and dest.stat().st_size:
                verify(dest)
                return
            os.replace(temp, dest)
            return
        except Exception as exc:
            errors.append(choice + ": " + str(exc)[:200])
        finally:
            temp.unlink(missing_ok=True)
    raise RuntimeError("; ".join(errors))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["auto","drive","official","manual"], default="auto")
    args = parser.parse_args()
    from speech_paths import VOICES
    install(VOICES, args.source,
            lambda **kw: print(kw.get("message", str(kw.get("received",0))+" bytes"), flush=True))
