"""Small PWA server with a Microsoft Edge TTS adapter."""
from __future__ import annotations

import asyncio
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
# The library already retries early WebSocket closures. A small outer retry
# helps when independent requests intermittently return no audio on Render.
MAX_ATTEMPTS = 3
LOCAL_PIPER_ENABLED = os.environ.get("SPEECH_ENABLE_PIPER", "0") == "1"
PIPER_MODEL = Path(__file__).resolve().parent / "voices" / "ru_RU-irina-medium.onnx"
app = FastAPI(title="Speech PWA", docs_url=None, redoc_url=None)


class Request(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    voice: str = "ru-RU-DmitryNeural"
    rate: int = Field(default=0, ge=-40, le=40)


async def fetch_audio(request: Request) -> bytes:
    """Run one fresh Edge TTS request, rejecting incomplete/empty results."""
    parts = []
    communicator = edge_tts.Communicate(
        request.text, voice=request.voice, rate=f"{request.rate:+d}%"
    )
    async for packet in communicator.stream():
        if packet.get("type") == "audio":
            parts.append(packet["data"])
    result = b"".join(parts)
    if not result:
        raise edge_tts.exceptions.NoAudioReceived("No audio data from Edge TTS")
    return result


@app.get("/api/engines")
async def engines():
    """Advertise Piper only when the local runtime and model are configured."""
    return {"edge": True, "piper": LOCAL_PIPER_ENABLED and PIPER_MODEL.is_file()}


@app.post("/api/piper")
async def piper_speech(request: Request):
    """Optional offline engine. Disabled on Render and bound to localhost in setup."""
    if not LOCAL_PIPER_ENABLED or not PIPER_MODEL.is_file():
        raise HTTPException(404, "Локальный Piper не установлен.")
    if request.voice != "piper:ru":
        raise HTTPException(422, "Unsupported Piper voice")
    if not request.text.strip():
        raise HTTPException(422, "Text must not be empty")
    try:
        from local_piper import synthesize_mp3
        result = await asyncio.to_thread(
            synthesize_mp3, request.text, request.rate, PIPER_MODEL
        )
    except Exception as exc:
        logger.exception("Local Piper failed: %s", type(exc).__name__)
        raise HTTPException(502, "Ошибка локального Piper. Проверь модель и установленные зависимости.") from exc
    return Response(
        content=result, media_type="audio/mpeg",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/tts")
async def synthesize(request: Request):
    if not request.text.strip():
        raise HTTPException(422, "Text must not be empty")
    if request.voice not in VOICES:
        raise HTTPException(422, "Unsupported voice")

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = await fetch_audio(request)
            if attempt > 1:
                logger.info("Edge TTS succeeded on attempt %d voice=%s rate=%d",
                            attempt, request.voice, request.rate)
            return Response(
                content=result, media_type="audio/mpeg",
                headers={"Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff"},
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            # Log the exception type, voice and speed, never the spoken text.
            logger.warning(
                "Edge TTS attempt %d/%d failed: %s voice=%s rate=%d",
                attempt, MAX_ATTEMPTS, type(exc).__name__,
                request.voice, request.rate,
            )
            if attempt == MAX_ATTEMPTS:
                logger.error("Edge TTS failed after %d attempts", MAX_ATTEMPTS)
                raise HTTPException(
                    status_code=502,
                    detail="Microsoft Edge TTS не ответил после нескольких попыток. "
                           "Попробуйте другой голос или повторите позже.",
                ) from exc
            await asyncio.sleep(attempt)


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
        "", "index.html", "app.js", "theme.js", "audio-cache.js", "styles.css", "manifest.webmanifest",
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
