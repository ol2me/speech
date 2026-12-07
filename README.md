# Speech — installable Text-to-Speech web app

A minimal Material 3 / Material You-inspired progressive web application for Android, iOS and desktop. Paste text or upload a local UTF-8 `.txt` / `.md` document, then listen with Microsoft's online Edge TTS voices. Free to prototype, with no account and no API key.

## Features

- Paste text or upload TXT / Markdown files (up to 1 MB).
- Russian voices Dmitry / Svetlana; English voices Guy / Jenny.
- Speed, playback, pause/resume, stop and progress.
- Download the synthesized text as a single MP3 file (long documents are synthesized in segments; slight pauses may occur at boundaries).
- Long texts are split into small segments (up to 200,000 characters total).
- Material 3-inspired palettes (lavender, ocean, teal, sage, rose) and theme modes System / Light / Dark; settings saved in localStorage.
- System mode follows the browser/OS light/dark preference. Wallpaper-extracted Android Dynamic Color is not available to this PWA.
- Responsive, installable PWA.
- No server-side text/audio storage.

## Fast MP3 and offline mode

- MP3 export runs **two synthesis requests concurrently** rather than sequentially. This is a conservative default for the unofficial Edge service.
- Generated fragments are cached in **IndexedDB on your device**, keyed by SHA-256 of the voice, speed and fragment. No original document is stored in this cache.
- If an export fails, choose **Download MP3** again: completed fragments are reused even after a page refresh, unless your browser clears site data. Cache best-effort trims after about 160 fragments; older content may need re-synthesis.
- First-time exports still require network and can fail if Microsoft rate-limits requests. No guaranteed 2× speedup.
- MP3 files are assembled from ordered audio fragments; brief gaps are possible.

### Offline Piper on Surface Pro 7 (Windows)

**Optional:** the Render-hosted application never installs Piper. To run entirely locally:

1. Install Python 3.11+ with the Windows Python launcher (`py -3 --version`), and Git.
2. Clone this repository or download the source to your Windows PC.
3. Run **`start-local-windows.bat`** from the repository folder. On first launch, it creates `.venv` and installs core dependencies. Install Piper Irina optionally in the model manager.
4. Open **http://127.0.0.1:8000** on the Surface. Select **Piper · русский (офлайн)** in the voices list; the regular Microsoft voices are still available with internet.
5. Download MP3 the usual way. Local Piper runs without sending text to Microsoft; unlike Edge, it needs no internet after initial installation.

The Piper model runs on CPU; exact speed and quality on the Surface Pro 7 Core i5 / 8 GB RAM are **not yet benchmarked**. The first installation requires internet, several hundred MB of storage and compatible Python wheels. If installation fails, send the terminal error.

Security: the local server listens on **127.0.0.1** only. It cannot be used from the phone automatically. For offline mode on the phone, a separate Android integration would be necessary.

**Licenses:** the modern `piper-tts` runtime is GPL-3.0; individual model voice licenses vary. The optional local installation must be reviewed before packaging/distribution as a proprietary commercial app. This repository does not redistribute voice models.

## Deployment: free Render web service

**GitHub Pages alone cannot run this app's Python Edge TTS backend.** A Python service is required for online synthesis.

1. Sign into [Render](https://dashboard.render.com/), connect GitHub and grant it permission to `ol2me/speech`.
2. Choose **New → Blueprint**, select this repository and deploy the `render.yaml` blueprint. Alternatively choose **New → Web Service** with Python, the Free plan, build command `pip install -r requirements.txt` and start command `uvicorn app:app --host 0.0.0.0 --port $PORT`.
3. Render supplies a live HTTPS URL, typically `https://ol2me-speech.onrender.com`; use the actual URL shown by Render.
4. Open the HTTPS URL on Android Chrome, tap menu → **Install app** or **Add to Home Screen**. On iPhone, open Safari, tap **Share → Add to Home Screen**.

The Render Free service may sleep after idle time and may take time to wake up. Its free tier is subject to change.

## Local development

Python 3.11+:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://localhost:8000. HTTPS hosting is required to install the PWA on a phone.

## Tests

```sh
pip install -r requirements-dev.txt
python -m pytest -q
node --check public/app.js
```

## Caveats and privacy

- The API makes up to three synthesis attempts for intermittent upstream failures, which may delay errors. Repeated failures can still occur due to Microsoft-side voice availability, throttling or Render's outbound IP. Check Render Logs for the exception class without logging document contents.
- The `edge-tts` library uses Microsoft's Edge Read Aloud online endpoint, **not an official commercial API**. Availability and commercial usage terms are not guaranteed; review the terms before distributing this commercially. Service changes can interrupt synthesis.
- Uploaded files are read locally in the browser. Audio requests send chunks of text through your deployed Render backend to Microsoft, on pressing **Слушать**. Do not use sensitive documents.
- Audio is not stored by the server. Requires internet for synthesis.
- On mobile, background playback and seamless transitions between long-text segments can be limited by the browser/OS. Generation of a segment can briefly interrupt playback.
- Do not deploy as a large-scale public free TTS relay without rate limiting.


## Fix: local MP3 caching script

The FastAPI static-file allowlist includes `audio-cache.js`. If a browser cannot load the optional cache, speech synthesis and MP3 export still work without caching. Refresh the local application after updating the repository.

## MP3 file names and locations

Exports use the device's local date (YYYYMMDD) and the first two words of the prepared text, e.g. `20261207-Привет мир.mp3`. The local Windows server writes directly to `~/Downloads/Speech` and displays the actual full path; existing files are preserved with numeric suffixes. On Render the browser manages downloads, so the app displays the suggested filename and does not claim to know the actual filesystem path.

## Optional Silero Russian voices (Windows)
Stop the local server, run `install-silero-windows.bat` once, then restart using `start-local-windows.bat`. This installs CPU PyTorch and the Silero v5.6 Russian model separately. Five voices appear when the model exists. Synthesis stays local; speed uses FFmpeg atempo. Allow several GB free disk space. Personal evaluation only until model licensing is verified. Performance and quality on the Surface are not benchmarked. The cloud server does not load Silero.

Silero v5.6 (`voices/v5_6_ru.pt`) is preferred when present; v5.5 remains supported. A manually downloaded complete official model does not need to be renamed or downloaded again. Cache keys distinguish model versions.

## Speech Studio 0.2.0 beta
Silero studio controls provide 24/48 kHz, auto stress and ё, manual `+` stress marks, optional public-speaking paragraph pauses, a browser-local pronunciation dictionary, and limited Russian Bible-reference expansion. SSML accepts a single well-formed block of up to 2500 characters (speak, p, s, break and prosody); pauses are limited to 2 seconds. Preview or regenerate the current paragraph; the full export reuses matching cached paragraph audio. Settings are saved locally. The reference expander is intentionally limited; check the prepared reading of complex references manually. Model question/exclamation behavior depends on the model itself. See https://github.com/snakers4/silero-models/wiki/SSML .

## 0.2.1 beta — recommended defaults and Mac scripts
Silero defaults: public-speaking mode, 48 kHz, 500 ms paragraph pause, auto stress and yo, Bible reference expansion and editable starter pronunciation dictionary. Existing settings migrate once; custom dictionary and available saved voice are preserved. Reset recommended settings from the studio panel. All pronunciation rules are editable and should be checked by listening.
Windows launcher now skips dependency installation when required imports are available. Silero installer shows download progress.
macOS experimental setup: install a compatible Python (3.12 recommended), unpack the repository, open Terminal in its directory, run `bash install-silero-macos.sh` and then `bash start-local-macos.sh`. Open http://127.0.0.1:8000. Apple Silicon / Intel compatibility must be tested; Intel may need an older supported PyTorch/Python combination. Piper on Mac is not installed by these scripts. Models are downloaded separately from official sources; observe model licenses.

## 0.2.2 beta
Reference vocabulary covers 66 Bible books, including common Russian abbreviations, single verses, ranges and comma-separated verses within one chapter. Ambiguous `1 Цар` / `2 Цар` references are preserved, as are unsupported formats. Verify complex references manually. User dictionary import merges rules, with imported duplicates taking priority; export saves a UTF-8 TXT. Prepared-text preview lets users inspect current paragraph before synthesis. Original text is not changed.

## 0.2.3 beta — local audio library
Local mode has a My recordings panel showing up to 100 recent MP3 files in the active export folder, including existing files. Choose folder opens a native Tk directory picker (Tkinter is needed); Open folder invokes Explorer/Finder. Preferences live in ~/.speech/library.json, outside Git. Reset restores ~/Downloads/Speech. Changing folders does not move or delete files. These endpoints require loopback and a same-origin custom header and are disabled on Render. No cloud history is stored.

## 0.2.4 beta — local model manager
Local panel reports model files, sizes, missing Python modules and available disk space. Explicit installation uses fixed official model URLs and package names, a single job at a time, temporary downloads, progress when Content-Length is known, and timeouts. Existing nonempty files are not overwritten. Silero archive structure is checked on new downloads, not a cryptographic signature. Restart local server after installing. No model installation on Render. Runtime compatibility requires actual synthesis testing.

## 0.2.5 beta — update checks
Local About and updates panel shows the version and Git commit. Explicit check uses git ls-remote with existing authentication and no interactive login. It never downloads or executes new code. A different remote revision is not necessarily newer; use git pull --ff-only origin main after stopping the server. Dirty tracked files and unexpected remotes/branches block checks. ZIP installs need a new archive. Friends may download source or a separately shared archive from the public repository. No tokens in browser storage.

## 0.2.6 beta — experimental Kokoro-RU
Install Python 3.12 separately (existing Speech environment is unchanged). Run `install-kokoro-windows.bat` or `bash install-kokoro-macos.sh`. Downloads two quantized ONNX checkpoints and three voice packs from zaakirio/kokoro-ru (OpenRAIL; review terms before redistribution). No remote Python source or pickle weights are executed by this installer. It tests all three voices before marking the installation ready. Restart Speech. The initial implementation uses stock eSpeak/Misaki Russian phonemization, not the upstream RUAccent frontend, so stress accuracy may be worse than Silero. Each request starts a separate worker to avoid incompatible dependencies and shared RAM; speed is not benchmarked. Silero studio settings do not apply to Kokoro yet. Internet is needed only for installation. If installation fails, continue using Silero; no existing environment is modified. See https://huggingface.co/zaakirio/kokoro-ru .

## 0.3.0 beta — shareable source distributions
See INSTALL-RU.md. Windows and macOS launchers install only core dependencies, then open the browser after the server is healthy. Optional local voices are installed through the manager; existing virtual environments and models are retained. Kokoro is deferred and excluded from distribution installers (experimental code stays in Git). GitHub Actions builds two small ZIP artifacts; these are not standalone signed native installers. The repository is public. Download artifacts with authorized access and share ZIPs privately, subject to applicable licenses.

## 0.3.1 beta — optional Kokoro
Kokoro is visible in the model manager and can be installed explicitly in a separate environment. No automatic downloads. Distributions include the small installer scripts, not the models or environments. Python 3.12 required; install status is shown by stage, download details in console. Experimental inference is still unverified on real machines.

## 0.3.2 beta — Silero download mirror
Explicit model installation supports Google Drive, official Silero server, automatic Drive-first fallback and local file picker. New v5.6 downloads must match the SHA-256 provided by the owner of a working local copy; this is not an independently published upstream checksum. gdown is installed only when Drive is used. Existing files are not overwritten. Drive availability and quota are not guaranteed. Model attribution: Silero Team (https://github.com/snakers4/silero-models); original model license applies. The mirror is supplied by the user.

## Downloads
See [GitHub Releases](https://github.com/ol2me/speech/releases) for beta distributions and checksums. Russian installation guide: [INSTALL-RU.md](INSTALL-RU.md). Releases contain scripts and source only, not voice weights or virtual environments.

## 0.3.3 beta — maintenance
The storage panel reports cached audio size and permits clearing clips without deleting saved MP3s. Export/import validated browser preferences as JSON, including dictionary, theme and model source (not the local export directory). Diagnostic JSON includes platform, Python, model inventory and free space, never document text, paths or logs. No automatic model deletion. Package releases remain separate from Git updates.

## Release workflow
The root VERSION file defines the package and GitHub release version. Run the **Publish Speech beta (current VERSION)** workflow on main to test, package, verify SHA-256 and publish the current prerelease. Existing releases are not overwritten. Update RELEASE.md and interface/installation documentation when changing versions.

## 0.4.0 beta — desktop workspace
Responsive two-column editor/studio layout on wide screens, four management cards on very wide screens, mobile layout retained. Optional native-window prototype: in the existing local environment install `pip install -r requirements-desktop.txt` and run `python desktop.py` after stopping the browser server. The browser launcher is unchanged. Webview profile is separate; export/import preferences when migrating. Native downloads, audio, OS webview dependencies and model installation must be tested on real Windows/macOS before packaging. No standalone installer yet.

## 0.4.1 beta — settings dialog
Moved model management, storage/backup/diagnostics and app information into a modal settings dialog beside the appearance button. Local-only controls remain restricted to local mode. The recording library stays in the main workspace. Keyboard tab navigation and Escape supported. Native installers are not yet built.

## 0.4.2 beta — Silero studio dialog
Studio parameters and pronunciation dictionary are in a separate responsive modal. Paragraph preview and regeneration stay on the workspace for quick access to selected text. Closing the dialog preserves editor text and automatically saved settings.

## 0.4.3 beta — experimental Windows installer
Manually run the Windows installer workflow to build an unsigned x64 per-user Setup EXE. Bundles pinned checksum-verified Astral CPython 3.12.16 and core dependencies; no system Python installation or PATH changes. First launch creates a user environment in %LOCALAPPDATA%/Speech/data; voice models and optional packages remain outside program files. Existing Git/source models are not copied automatically. WebView2 must be available on Windows. Workflow tests silent installation and imports, not interactive audio or model installation. macOS DMG is not yet implemented. See INSTALL-RU.md.

## 0.4.4 beta
Windows native window icon and AppUserModelID; explicit local Silero picker imports the verified model before installing dependencies. Existing model files remain protected. Native icon and file dialog require real Windows verification.
