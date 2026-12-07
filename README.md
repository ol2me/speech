# Speech — installable Text-to-Speech web app

A minimal Material 3 / Material You-inspired progressive web application for Android, iOS and desktop. Paste text or upload a local UTF-8 `.txt` / `.md` document, then listen with Microsoft's online Edge TTS voices. Free to prototype, with no account and no API key.

## Features

- Paste text or upload TXT / Markdown files (up to 1 MB).
- Russian voices Dmitry / Svetlana; English voices Guy / Jenny.
- Speed, playback, pause/resume, stop and progress.\n- Download the synthesized text as a single MP3 file (long documents are synthesized in segments; slight pauses may occur at boundaries).
- Long texts are split into small segments (up to 200,000 characters total).
- Material 3-inspired palettes (lavender, ocean, teal, sage, rose) and theme modes System / Light / Dark; settings saved in localStorage.\n- System mode follows the browser/OS light/dark preference. Wallpaper-extracted Android Dynamic Color is not available to this PWA.\n- Responsive, installable PWA.
- No server-side text/audio storage.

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
pytest -q
node --check public/app.js
```

## Caveats and privacy

- The API makes up to three synthesis attempts for intermittent upstream failures, which may delay errors. Repeated failures can still occur due to Microsoft-side voice availability, throttling or Render's outbound IP. Check Render Logs for the exception class without logging document contents.\n- The `edge-tts` library uses Microsoft's Edge Read Aloud online endpoint, **not an official commercial API**. Availability and commercial usage terms are not guaranteed; review the terms before distributing this commercially. Service changes can interrupt synthesis.
- Uploaded files are read locally in the browser. Audio requests send chunks of text through your deployed Render backend to Microsoft, on pressing **Слушать**. Do not use sensitive documents.
- Audio is not stored by the server. Requires internet for synthesis.
- On mobile, background playback and seamless transitions between long-text segments can be limited by the browser/OS. Generation of a segment can briefly interrupt playback.
- Do not deploy as a large-scale public free TTS relay without rate limiting.
