"""Small PWA server with a Microsoft Edge TTS adapter."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import sys
import platform
from pathlib import Path
from typing import Literal

import edge_tts
import local_library
import local_models
import local_updates
import local_kokoro
from speech_paths import VOICES as MODEL_DIR
from fastapi import FastAPI, HTTPException, Request as HttpRequest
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
PIPER_MODEL = MODEL_DIR / "ru_RU-irina-medium.onnx"
SILERO_DIR = MODEL_DIR


def silero_model_path():
    return next((SILERO_DIR / name for name in ("v5_6_ru.pt", "v5_5_ru.pt") if (SILERO_DIR / name).is_file() and (SILERO_DIR / name).stat().st_size > 0), None)

SILERO_VOICES = frozenset({"xenia", "kseniya", "baya", "aidar", "eugene"})
app = FastAPI(title="Speech PWA", docs_url=None, redoc_url=None)


class Request(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    voice: str = "ru-RU-DmitryNeural"
    rate: int = Field(default=0, ge=-40, le=40)
    sample_rate: Literal[24000, 48000] = 24000
    pause_ms: int = Field(default=0, ge=0, le=2000)
    ssml: bool = False
    auto_stress: bool = True
    auto_yo: bool = True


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


LOCAL_SAVE_DIR = Path.home() / "Downloads" / "Speech"
MAX_EXPORT_BYTES = 160 * 1024 * 1024


def save_local_mp3(filename: str, data: bytes) -> Path:
    if not re.fullmatch(r"\d{8}-[\w -]{1,100}\.mp3", filename, re.UNICODE):
        raise ValueError("Invalid audio filename")
    folder = local_library.directory(LOCAL_SAVE_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    stem = filename[:-4]
    for number in range(10000):
        name = filename if number == 0 else f"{stem} ({number}).mp3"
        destination = folder / name
        try:
            with destination.open("xb") as output:
                try:
                    output.write(data)
                except BaseException:
                    output.close()
                    destination.unlink(missing_ok=True)
                    raise
            return destination.resolve()
        except FileExistsError:
            continue
    raise OSError("Too many files with this name")


def require_local(request: HttpRequest):
    # No filesystem endpoints on the hosted instance or cross-origin pages.
    if request.headers.get("sec-fetch-site") not in {None, "same-origin", "none"}:
        raise HTTPException(403, "Same origin required")
    if not LOCAL_PIPER_ENABLED or request.client is None or request.client.host not in {"127.0.0.1", "::1"}:
        raise HTTPException(404, "Local saving unavailable")
    if request.url.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise HTTPException(403, "Local host required")
    if request.headers.get("x-speech-local-save") != "1":
        raise HTTPException(403, "Local save header required")
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Invalid origin")



@app.get("/api/library")
async def library(request: HttpRequest):
    require_local(request)
    folder = local_library.directory(LOCAL_SAVE_DIR)
    try:
        items = await asyncio.to_thread(local_library.recordings, folder)
    except OSError as exc:
        raise HTTPException(500, "Не удалось прочитать папку MP3.") from exc
    return {"directory": str(folder), "items": items}


@app.post("/api/library/choose")
async def library_choose(request: HttpRequest):
    require_local(request)
    try:
        folder = await asyncio.to_thread(local_library.choose_directory, local_library.directory(LOCAL_SAVE_DIR))
    except Exception as exc:
        raise HTTPException(500, "Не удалось открыть выбор папки. Проверь наличие Tkinter.") from exc
    return {"directory": str(folder or local_library.directory(LOCAL_SAVE_DIR)), "changed": folder is not None}


@app.post("/api/library/reset")
async def library_reset(request: HttpRequest):
    require_local(request)
    LOCAL_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    local_library.set_directory(LOCAL_SAVE_DIR)
    return {"directory": str(LOCAL_SAVE_DIR)}


@app.post("/api/library/open")
async def library_open(request: HttpRequest):
    require_local(request)
    try:
        await asyncio.to_thread(local_library.open_folder, local_library.directory(LOCAL_SAVE_DIR))
    except OSError as exc:
        raise HTTPException(500, "Не удалось открыть папку.") from exc
    return {"status": "ok"}


@app.post("/api/save-local")
async def save_local(request: HttpRequest):
    require_local(request)
    filename = request.query_params.get("filename", "")
    if not re.fullmatch(r"\d{8}-[\w -]{1,100}\.mp3", filename, re.UNICODE):
        raise HTTPException(422, "Invalid audio filename")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_EXPORT_BYTES:
            raise HTTPException(413, "MP3 exceeds local save limit")
        data.extend(chunk)
    if not data:
        raise HTTPException(422, "Empty audio")
    try:
        path = await asyncio.to_thread(save_local_mp3, filename, bytes(data))
    except OSError as exc:
        raise HTTPException(500, "Не удалось сохранить MP3 в локальную папку.") from exc
    return {"filename": path.name, "path": str(path)}


@app.get("/api/models")
async def model_inventory(request: HttpRequest):
    require_local(request)
    return await asyncio.to_thread(local_models.inventory, SILERO_DIR)


@app.post("/api/models/silero/choose")
async def model_choose(request: HttpRequest):
    require_local(request)
    try:
        return await asyncio.to_thread(local_models.import_silero_file, SILERO_DIR)
    except (OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc)[:250]) from exc
    except Exception as exc:
        raise HTTPException(500, "Не удалось открыть файл модели. Проверь журнал запуска.") from exc


@app.post("/api/models/{engine}/install")
async def model_install(engine: str, request: HttpRequest, source: Literal['auto','drive','official','manual'] = 'auto'):
    require_local(request)
    if engine not in local_models.MODELS and engine != "kokoro":
        raise HTTPException(404, "Unknown model")
    if not local_models.start(engine, SILERO_DIR, source):
        raise HTTPException(409, "Установка уже выполняется.")
    return {"status": "started"}


@app.get("/api/diagnostics")
async def diagnostics(request: HttpRequest):
    require_local(request)
    info = await asyncio.to_thread(local_models.inventory, SILERO_DIR)
    return {"version": local_updates.VERSION, "python": platform.python_version(),
            "system": platform.system(), "architecture": platform.machine(),
            "free_bytes": info["free_bytes"], "models": info["models"],
            "installation_state": info["job"]["state"]}


@app.get("/api/updates")
async def update_status(request: HttpRequest):
    require_local(request)
    return await asyncio.to_thread(local_updates.status)


@app.post("/api/updates/check")
async def update_check(request: HttpRequest):
    require_local(request)
    return await asyncio.to_thread(local_updates.status, True)


@app.get("/api/engines")
async def engines():
    """Advertise Piper only when the local runtime and model are configured."""
    return {"edge": True, "piper": LOCAL_PIPER_ENABLED and PIPER_MODEL.is_file() and PIPER_MODEL.with_suffix(".onnx.json").is_file() and not local_models.missing("piper"), "local_save": LOCAL_PIPER_ENABLED, "silero": LOCAL_PIPER_ENABLED and silero_model_path() is not None and not local_models.missing("silero"), "silero_version": silero_model_path().stem if LOCAL_PIPER_ENABLED and silero_model_path() else None, "kokoro": LOCAL_PIPER_ENABLED and local_kokoro.ready()}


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


@app.post("/api/silero")
async def silero_speech(request: Request):
    model_path = silero_model_path() if LOCAL_PIPER_ENABLED else None
    if model_path is None:
        raise HTTPException(404, "Локальный Silero не установлен.")
    if not request.voice.startswith("silero:") or request.voice[7:] not in SILERO_VOICES:
        raise HTTPException(422, "Unsupported Silero voice")
    if not request.text.strip():
        raise HTTPException(422, "Text must not be empty")
    try:
        from local_silero import synthesize_mp3
        result = await asyncio.to_thread(
            synthesize_mp3, request.text, request.rate, request.voice[7:], model_path,
            request.sample_rate, request.pause_ms, request.ssml, request.auto_stress, request.auto_yo
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        logger.exception("Local Silero failed: %s", type(exc).__name__)
        raise HTTPException(502, "Ошибка Silero. Проверь консоль локального сервера.") from exc
    return Response(content=result, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/kokoro")
async def kokoro_speech(request: Request):
    if not LOCAL_PIPER_ENABLED or not local_kokoro.ready():
        raise HTTPException(404, "Локальный Kokoro не установлен.")
    if request.voice not in {"kokoro:sveta", "kokoro:masha", "kokoro:dima"} or not request.text.strip():
        raise HTTPException(422, "Invalid Kokoro voice or text")
    try:
        result = await asyncio.to_thread(local_kokoro.synthesize_mp3, request.text, request.rate, request.voice[7:])
    except Exception as exc:
        logger.warning("Kokoro failed: %s", type(exc).__name__)
        raise HTTPException(502, "Ошибка Kokoro. Проверь установку и попробуй короткий русский текст.") from exc
    return Response(content=result, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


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
        "", "index.html", "app.js", "theme.js", "audio-cache.js", "text-engine.js", "styles.css", "manifest.webmanifest",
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
