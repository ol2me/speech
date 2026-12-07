@echo off
setlocal
cd /d "%~dp0"
echo Speech Local - Windows Piper + Edge TTS
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 (
    echo Python 3 is required. Install it and retry.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,edge_tts,piper_tts,imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements-local.txt
  if errorlevel 1 (
    echo Failed to install local dependencies.
    pause
    exit /b 1
  )
)
if not exist "voices\ru_RU-irina-medium.onnx" (
  if not exist voices mkdir voices
  echo Downloading the Piper Irina Russian model...
  ".venv\Scripts\python.exe" -m piper_tts.download_voices --data-dir voices ru_RU-irina-medium
  if errorlevel 1 (
    echo Model download failed. Check network and try again.
    pause
    exit /b 1
  )
)
set SPEECH_ENABLE_PIPER=1
echo Open http://127.0.0.1:8000 in a browser.
start "" "http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
