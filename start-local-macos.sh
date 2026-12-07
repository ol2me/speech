#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if ! command -v python3.12 >/dev/null 2>&1; then
    echo "Install Python 3.12 from python.org first."
    exit 1
  fi
  python3.12 -m venv .venv
fi
PY=.venv/bin/python
if ! "$PY" -c 'import fastapi, uvicorn, edge_tts, imageio_ffmpeg' 2>/dev/null; then
  "$PY" -m pip install -r requirements.txt 'imageio-ffmpeg>=0.6,<1'
fi
export SPEECH_ENABLE_PIPER=1
exec "$PY" launch_local.py
