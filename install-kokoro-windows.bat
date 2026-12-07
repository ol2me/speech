@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-kokoro\Scripts\python.exe" (
  py -3.12 -m venv .venv-kokoro
  if errorlevel 1 goto failed
)
".venv-kokoro\Scripts\python.exe" -m pip install -r requirements-kokoro.txt
if errorlevel 1 goto failed
".venv-kokoro\Scripts\python.exe" install_kokoro.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Kokoro setup failed. Existing Speech models are unchanged.
echo Python 3.12 is recommended. See README.md.
pause
exit /b 1
