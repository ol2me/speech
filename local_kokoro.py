"""Experimental Kokoro-RU ONNX bridge, isolated from Silero/Piper packages."""
import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "voices" / "kokoro-ru"
PYTHON = ROOT / ".venv-kokoro" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LOCK = threading.Lock()
FILES = ("config.json", "onnx/model_quantized.onnx", "onnx/model_dima_quantized.onnx",
         "voices/sveta.bin", "voices/masha.bin", "voices/dima.bin")

def ready():
    return PYTHON.is_file() and (ASSETS / ".verified").is_file() and all(
        (ASSETS / file).is_file() and (ASSETS / file).stat().st_size > 0 for file in FILES)

def synthesize_mp3(text, rate, speaker):
    if not ready():
        raise RuntimeError("Run the separate Kokoro installer first")
    with LOCK, tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "audio.mp3"
        result = subprocess.run([str(PYTHON), str(ROOT / "kokoro_worker.py"), str(output)],
            input=json.dumps({"text": text, "rate": rate, "speaker": speaker}, ensure_ascii=False),
            encoding="utf-8", capture_output=True, timeout=240,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "HF_HUB_OFFLINE": "1"})
        if result.returncode or not output.is_file():
            raise RuntimeError("Kokoro inference failed; run installer smoke test")
        return output.read_bytes()
