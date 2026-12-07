#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
PY=.venv/bin/python
"$PY" -m pip install -r requirements.txt torch numpy imageio-ffmpeg
mkdir -p voices
if [ ! -s voices/v5_6_ru.pt ] && [ ! -s voices/v5_5_ru.pt ]; then
  curl --fail --location --connect-timeout 20 --retry 2 --progress-bar https://models.silero.ai/models/tts/ru/v5_6_ru.pt -o voices/v5_6_ru.pt.part
  mv voices/v5_6_ru.pt.part voices/v5_6_ru.pt
fi
echo "Silero installed. Run bash start-local-macos.sh"
