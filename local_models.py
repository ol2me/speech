"""Local model inventory and explicit, allowlisted installation jobs."""
import importlib.util
import os
import shutil
import subprocess
import sys
import threading
import urllib.request
import zipfile
from pathlib import Path
import local_kokoro
import silero_download

LOCK = threading.Lock()
JOB = {"state": "idle", "message": "", "received": 0, "total": 0}
MODELS = {
    "silero": ("v5_6_ru.pt", "https://models.silero.ai/models/tts/ru/v5_6_ru.pt"),
    "piper": ("ru_RU-irina-medium.onnx", "https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/irina/medium/ru_RU-irina-medium.onnx"),
}
MODULES = {"silero": ("torch", "numpy", "imageio_ffmpeg"),
           "piper": ("piper_tts", "imageio_ffmpeg")}

def missing(engine):
    return [name for name in MODULES[engine] if importlib.util.find_spec(name) is None]

def inventory(folder):
    items = []
    for engine, (filename, _) in MODELS.items():
        path = folder / filename
        if engine == "silero" and not path.is_file():
            old = folder / "v5_5_ru.pt"
            if old.is_file():
                path = old
        size = path.stat().st_size if path.is_file() else 0
        config = path.with_suffix(".onnx.json")
        present = size > 0 and (engine != "piper" or (config.is_file() and config.stat().st_size > 0))
        deps = missing(engine)
        items.append({"id": engine, "filename": path.name, "bytes": size,
                      "model_present": present, "missing": deps,
                      "ready": present and not deps})
    kokoro_size = sum((local_kokoro.ASSETS / name).stat().st_size for name in local_kokoro.FILES if (local_kokoro.ASSETS / name).is_file())
    items.append({"id": "kokoro", "filename": "Kokoro-RU (ONNX)", "bytes": kokoro_size,
                  "model_present": local_kokoro.ready(), "missing": [], "ready": local_kokoro.ready()})
    with LOCK:
        job = dict(JOB)
    return {"models": items, "job": job, "free_bytes": shutil.disk_usage(folder.parent).free}

def update(**values):
    with LOCK:
        JOB.update(values)

def download(url, destination, validator=None):
    if destination.is_file() and destination.stat().st_size > 0:
        return
    temporary = destination.with_name(destination.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            total = int(response.headers.get("Content-Length") or 0)
            received = 0
            update(message="Downloading " + destination.name, received=0, total=total)
            with temporary.open("wb") as output:
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > 1024 * 1024 * 1024:
                        raise ValueError("Model exceeds download limit")
                    output.write(chunk)
                    update(received=received)
        if not received or (total and received != total):
            raise ValueError("Incomplete download")
        if validator and not validator(temporary):
            raise ValueError("Invalid model archive")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)

def import_silero_file(folder):
    """Pick and verify the model before installing Python dependencies."""
    with LOCK:
        if JOB["state"] == "running":
            raise RuntimeError("Установка уже выполняется")
        JOB.update(state="running", message="Выбор локального файла Silero", received=0, total=0)
    try:
        selected = silero_download.choose_file()
        silero_download.install(folder, "manual", update, selected=selected)
        return {"filename": selected.name, "bytes": selected.stat().st_size}
    finally:
        update(state="idle", message="", received=0, total=0)

def install(engine, folder, source='auto'):
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if engine == "kokoro":
            local_kokoro.install_optional(update)
            update(state="done", message="Kokoro installed")
            return
        deps = missing(engine)
        if deps:
            update(message="Installing Python dependencies (may take several minutes)")
            packages = ["imageio-ffmpeg>=0.6,<1"]
            if engine == "silero":
                packages.append("numpy")
                if "torch" in deps:
                    cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "torch"]
                    if sys.platform == "win32":
                        cmd += ["--index-url", "https://download.pytorch.org/whl/cpu"]
                    subprocess.run(cmd, check=True, timeout=1800)
            else:
                packages.append("piper-tts>=1.9,<2")
            subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", *packages], check=True, timeout=1800)
            import importlib
            importlib.invalidate_caches()
        filename, url = MODELS[engine]
        path = folder / filename
        if engine == "piper":
            download(url + ".json", path.with_suffix(".onnx.json"))
            download(url, path)
        else:
            silero_download.install(folder, source, update)
        update(state="done", message="Installed. Restart Speech if dependencies were added.")
    except Exception as exc:
        update(state="error", message=type(exc).__name__ + ": " + str(exc)[:250])

def start(engine, folder, source='auto'):
    if engine not in MODELS and engine != "kokoro":
        raise ValueError("Unknown model")
    with LOCK:
        if JOB["state"] == "running":
            return False
        JOB.update(state="running", message="Preparing", received=0, total=0)
    threading.Thread(target=install, args=(engine, folder, source), daemon=True).start()
    return True
