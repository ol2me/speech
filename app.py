"""Small PWA server with a Microsoft Edge TTS adapter."""
from __future__ import annotations

import logging
import os
from pathlib import Path

import edge_tts
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

logger = logging.getLogger("speech.tts")
ROOT = Path(__file__).resolve().parent / "public"
VOICES = frozenset({
    "ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural",
    "en-US-GuyNeural", "en-US-JennyNeural",
})
app = FastAPI(title="Speech PWA", docs_url=None, redoc_url=None)


class Request(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    voice: str = "ru-RU-DmitryNeural"
    rate: int = Field(default=0, ge=-40, le=40)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/tts")
async def synthesize(request: Request):
    if not request.text.strip():
        raise HTTPException(422, "Text must not be empty")
    if request.voice not in VOICES:
        raise HTTPException(422, "Unsupported voice")

    audio_parts = []
    try:
        communicator = edge_tts.Communicate(
            request.text, voice=request.voice, rate=f"{request.rate:+d}%"
        )
        # Complete synthesis before sending HTTP 200. A streaming response
        # cannot change its status once Edge TTS fails halfway through.
        async for packet in communicator.stream():
            if packet.get("type") == "audio":
                audio_parts.append(packet["data"])
    except Exception as exc:
        logger.exception("Edge TTS failed for voice %s: %s", request.voice, type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail="Microsoft Edge TTS недоступен с сервера. Попробуйте другой голос или повторите позже.",
        ) from exc

    if not audio_parts:
        logger.error("Edge TTS returned no audio for voice %s", request.voice)
        raise HTTPException(
            status_code=502,
            detail="Microsoft Edge TTS не прислал звук. Попробуйте другой голос.",
        )
    return Response(
        content=b"".join(audio_parts),
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/service-worker.js")
async def service_worker():
    return FileResponse(
        ROOT / "service-worker.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/{path:path}")
async def static_files(path: str):
    allowed = {
        "", "index.html", "app.js", "styles.css", "manifest.webmanifest",
        "icon.svg", "icon-192.png", "icon-512.png",
    }
    if path not in allowed:
        raise HTTPException(404, "Not found")
    target = ROOT / (path or "index.html")
    if not target.is_file():
        raise HTTPException(404, "Not found")
    mime = {
        ".js": "application/javascript",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
    }.get(target.suffix)
    return FileResponse(target, media_type=mime)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
