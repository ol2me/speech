#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
PY=.venv/bin/python
"$PY" -m pip install -r requirements.txt torch numpy imageio-ffmpeg
if [ ! -s voices/v5_5_ru.pt ]; then
  "$PY" silero_download.py
fi
echo "Silero installed. Run bash start-local-macos.sh"
