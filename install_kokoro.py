"""Run only in a dedicated Python environment; download data, never remote code."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from huggingface_hub import hf_hub_download, HfApi

ROOT = Path(__file__).resolve().parent
from speech_paths import DATA, VOICES
ASSETS = VOICES / "kokoro-ru"
REPO = "zaakirio/kokoro-ru"
FILES = ("config.json", "onnx/model_quantized.onnx", "onnx/model_dima_quantized.onnx",
         "voices/sveta.bin", "voices/masha.bin", "voices/dima.bin")

def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    marker = ASSETS / ".verified"
    marker.unlink(missing_ok=True)
    revision = HfApi().model_info(REPO).sha
    print("Downloading ONNX data from", REPO, revision, flush=True)
    for name in FILES:
        print(name, flush=True)
        hf_hub_download(REPO, name, revision=revision, local_dir=ASSETS)
    with tempfile.TemporaryDirectory() as folder:
        for speaker in ("sveta", "masha", "dima"):
            print("Testing voice:", speaker, flush=True)
            output = Path(folder) / (speaker + ".mp3")
            subprocess.run([sys.executable, str(ROOT / "kokoro_worker.py"), str(output)],
                input=json.dumps({"text": "Привет! Как ваши дела?", "speaker": speaker, "rate": 0}, ensure_ascii=False),
                encoding="utf-8", env={**os.environ, "PYTHONIOENCODING":"utf-8","HF_HUB_OFFLINE":"1"},
                check=True, timeout=240)
            if not output.is_file() or not output.stat().st_size:
                raise RuntimeError("Empty test audio")
    marker.write_text(revision, encoding="utf-8")
    print("Kokoro ready. Restart Speech.", flush=True)

if __name__ == "__main__":
    main()
