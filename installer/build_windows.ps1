$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$root = (Get-Location).Path
$version = (Get-Content VERSION -Raw).Trim()
if ($version -notmatch '^\d+\.\d+\.\d+-beta$') { throw "Invalid VERSION" }
$stage = Join-Path $root "installer-stage"
if (Test-Path $stage) { throw "Remove old installer-stage before building" }
New-Item -ItemType Directory $stage | Out-Null
$archive = Join-Path $env:RUNNER_TEMP "speech-python.tar.gz"
$url = "https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.12.16%2B20261201-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
Invoke-WebRequest -Uri $url -OutFile $archive
if ((Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne "952f83b16f7e8023bac5e1c48dba9e4c1b9a14d63341eb5433c05869093acb97") { throw "Python runtime checksum mismatch" }
tar -xzf $archive -C $stage
if ($LASTEXITCODE) { throw "Runtime extraction failed" }
Move-Item (Join-Path $stage "python") (Join-Path $stage "runtime")
$python = Join-Path $stage "runtime\python.exe"
& $python -m pip install --no-cache-dir -r requirements.txt -r requirements-desktop.txt "imageio-ffmpeg>=0.6,<1"
if ($LASTEXITCODE) { throw "Core dependency installation failed" }
& $python -m pip check
if ($LASTEXITCODE) { throw "Dependency check failed" }
& $python -c "import tkinter,webview,uvicorn,fastapi,edge_tts,imageio_ffmpeg; print('Runtime imports OK')"
if ($LASTEXITCODE) { throw "Runtime import failed" }
$files = @("VERSION","desktop.py","speech_paths.py","app.py","local_library.py","local_models.py","silero_download.py","local_updates.py","local_piper.py","local_silero.py","local_kokoro.py","kokoro_worker.py","install_kokoro.py","requirements-kokoro.txt","requirements.txt","requirements-desktop.txt","README.md","INSTALL-RU.md")
foreach ($file in $files) { Copy-Item $file $stage }
Copy-Item public $stage -Recurse
New-Item -ItemType Directory (Join-Path $stage "installer") | Out-Null
Copy-Item installer/windows_launcher.py (Join-Path $stage "installer")
# Convert existing PNG to ICO using build-only Pillow, not a runtime dependency.
python -m pip install Pillow
if ($LASTEXITCODE) { throw "Pillow install failed" }
python -c "from PIL import Image; Image.open('public/icon-192.png').save('installer-stage/public/speech.ico', sizes=[(16,16),(32,32),(48,48),(128,128)])"
if ($LASTEXITCODE) { throw "Icon build failed" }
Push-Location $stage
& $python -c "import app; print('App import OK')"
if ($LASTEXITCODE) { throw "App import failed" }
Pop-Location
$iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
if (!(Test-Path $iscc)) { throw "Inno Setup compiler missing" }
$sourceFromIss = Join-Path (Join-Path $root "installer") "..\installer-stage"
if ((Resolve-Path $sourceFromIss).Path -ne (Resolve-Path $stage).Path) { throw "Installer source path mismatch" }
foreach ($required in @("runtime\python.exe","runtime\pythonw.exe","installer\windows_launcher.py","public\speech.ico","VERSION")) {
    if (!(Test-Path (Join-Path $stage $required) -PathType Leaf)) { throw "Missing installer file: $required" }
}
& $iscc "/DAppVersion=$version" "/O$root\installer-dist" "$root\installer\Speech.iss"
if ($LASTEXITCODE) { throw "Installer compilation failed" }
