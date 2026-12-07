#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv-kokoro/bin/python ]; then python3.12 -m venv .venv-kokoro; fi
.venv-kokoro/bin/python -m pip install -r requirements-kokoro.txt
.venv-kokoro/bin/python install_kokoro.py
