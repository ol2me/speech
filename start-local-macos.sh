#!/bin/bash
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Install Python from https://www.python.org/downloads/macos/"
  exit 1
fi
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
PY=.venv/bin/python
if ! "$PY" -c 'import fastapi, uvicorn, edge_tts, imageio_ffmpeg' 2>/dev/null; then
  "$PY" -m pip install -r requirements.txt imageio-ffmpeg
fi
export SPEECH_ENABLE_PIPER=1
echo "Open http://127.0.0.1:8000 in your browser. Ctrl+C stops Speech."
exec "$PY" -m uvicorn app:app --host 127.0.0.1 --port 8000
