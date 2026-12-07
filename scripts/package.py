"""Build small, explicit source distributions; exclude secrets, models and venvs."""
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
if not re.fullmatch(r"\d+\.\d+\.\d+-beta", VERSION):
    raise ValueError("Invalid VERSION")
COMMON = ["VERSION","speech_paths.py","desktop.py","requirements-desktop.txt","app.py","local_library.py","local_models.py","silero_download.py","local_updates.py","local_piper.py",
          "local_silero.py","local_kokoro.py","kokoro_worker.py","install_kokoro.py","requirements-kokoro.txt","launch_local.py","requirements.txt",
          "requirements-local.txt","README.md","INSTALL-RU.md"]
PLATFORMS = {
    "Windows": ["start-local-windows.bat","install-silero-windows.bat","create-shortcut-windows.ps1","install-kokoro-windows.bat"],
    "macOS": ["start-local-macos.sh","install-silero-macos.sh","Start-Speech.command","install-kokoro-macos.sh"],
}
def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    assets = [p for p in (ROOT / "public").iterdir() if p.is_file() and p.suffix in
              {".html",".css",".js",".svg",".png",".webmanifest"}]
    targets = []
    for platform, files in PLATFORMS.items():
        target = dist / ("Speech-" + VERSION + "-" + platform + ".zip")
        with ZipFile(target, "w", ZIP_DEFLATED) as archive:
            for p in [ROOT / name for name in COMMON + files] + assets:
                archive.write(p, "Speech/" + p.relative_to(ROOT).as_posix())
        with ZipFile(target) as archive:
            if archive.testzip() is not None or archive.read("Speech/VERSION").decode().strip() != VERSION:
                raise ValueError("Invalid distribution archive")
        targets.append(target)
        print(target)
    with (dist / "SHA256SUMS.txt").open("w", encoding="ascii", newline="\n") as output:
        for target in targets:
            with target.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            output.write(f"{digest}  {target.name}\n")
if __name__ == "__main__":
    main()
