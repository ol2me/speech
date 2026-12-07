@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run start-local-windows.bat first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install numpy
if errorlevel 1 goto failed
if not exist voices mkdir voices
if not exist "voices\v5_6_ru.pt" if not exist "voices\v5_5_ru.pt" (
 ".venv\Scripts\python.exe" -c "import urllib.request,os; p='voices/v5_6_ru.pt'; print('Downloading Silero model...', flush=True); urllib.request.urlretrieve('https://models.silero.ai/models/tts/ru/v5_6_ru.pt',p+'.part'); os.replace(p+'.part',p)"
 if errorlevel 1 goto failed
)
echo Silero installed. Restart Speech using start-local-windows.bat.
pause
exit /b 0
:failed
echo Silero installation failed. Existing Piper is unchanged.
pause
exit /b 1
