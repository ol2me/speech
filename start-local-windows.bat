@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,edge_tts,imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt "imageio-ffmpeg>=0.6,<1"
  if errorlevel 1 goto failed
)
set SPEECH_ENABLE_PIPER=1
".venv\Scripts\python.exe" launch_local.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Speech could not start. Install Python 3.12 x64 from python.org if needed.
echo Existing models and settings have not been removed.
pause
exit /b 1
