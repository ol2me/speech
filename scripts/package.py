"""Build small, explicit source distributions; exclude secrets, models and venvs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT = Path(__file__).resolve().parents[1]
COMMON = ["app.py","local_library.py","local_models.py","local_updates.py","local_piper.py",
          "local_silero.py","local_kokoro.py","launch_local.py","requirements.txt",
          "requirements-local.txt","README.md","INSTALL-RU.md"]
PLATFORMS = {
    "Windows": ["start-local-windows.bat","install-silero-windows.bat","create-shortcut-windows.ps1"],
    "macOS": ["start-local-macos.sh","install-silero-macos.sh","Start-Speech.command"],
}
def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    assets = [p for p in (ROOT / "public").iterdir() if p.is_file() and p.suffix in
              {".html",".css",".js",".svg",".png",".webmanifest"}]
    for platform, files in PLATFORMS.items():
        target = dist / ("Speech-0.3.0-beta-" + platform + ".zip")
        with ZipFile(target, "w", ZIP_DEFLATED) as archive:
            for p in [ROOT / name for name in COMMON + files] + assets:
                archive.write(p, "Speech/" + p.relative_to(ROOT).as_posix())
        print(target)
if __name__ == "__main__":
    main()
