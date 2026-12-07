"""GUI launcher for installed Speech; no system Python or PATH changes."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ["LOCALAPPDATA"]) / "Speech" / "data"
ENV = DATA / "python-env"
LOG = DATA / "launch.log"

def error(message):
    ctypes.windll.user32.MessageBoxW(None, message, "Speech", 0x10)

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    with LOG.open("w", encoding="utf-8") as log:
        sys.stdout = sys.stderr = log
        try:
            # The included runtime has the base dependencies. Keep optional
            # packages in a user-owned environment outside the installation.
            env = dict(os.environ, SPEECH_DATA_DIR=str(DATA), PYTHONUTF8="1",
                       PYTHONNOUSERSITE="1")
            env.pop("PYTHONHOME", None)
            env.pop("PYTHONPATH", None)
            python = ENV / "Scripts" / "python.exe"
            if not python.is_file():
                subprocess.run([str(ROOT / "runtime" / "python.exe"), "-m", "venv",
                                "--system-site-packages", str(ENV)],
                               env=env, stdout=log, stderr=log, check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW, timeout=180)
            # Use python.exe with CREATE_NO_WINDOW, not pythonw.exe:
            # stdout/stderr remain usable for uvicorn and model installers.
            process = subprocess.run([str(python), str(ROOT / "desktop.py")],
                                     cwd=ROOT, env=env, stdout=log, stderr=log,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
            if process.returncode:
                raise RuntimeError("Speech exited with code " + str(process.returncode))
        except Exception:
            traceback.print_exc(file=log)
            error("Speech could not start. See the local log:\n" + str(LOG))
            return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
