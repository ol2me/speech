"""Optional local-only Piper synthesizer. Not installed on the Render server."""
from __future__ import annotations

import io
import subprocess
import threading
import wave
from pathlib import Path

_lock = threading.Lock()
_voice = None
_model_loaded = None


def synthesize_mp3(text: str, rate: int, model_path: Path) -> bytes:
    """Synthesize Russian speech with Piper, then encode to MP3 using bundled FFmpeg."""
    if not model_path.is_file():
        raise FileNotFoundError("Download Piper Russian Irina voice first")
    # Keep a single model in memory; Piper sessions may not be thread-safe.
    global _voice, _model_loaded
    with _lock:
        from piper_tts import PiperVoice, SynthesisConfig
        import imageio_ffmpeg

        if _voice is None or _model_loaded != model_path:
            _voice = PiperVoice.load(str(model_path))
            _model_loaded = model_path
        stream = io.BytesIO()
        length_scale = 1 / (1 + rate / 100)
        config = SynthesisConfig(length_scale=length_scale)
        with wave.open(stream, "wb") as wav:
            _voice.synthesize_wav(text, wav, syn_config=config)
        wav_bytes = stream.getvalue()

    # Encode the WAV to an actual MP3; renaming WAV would create a broken file.
    executable = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        executable, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-f", "wav", "-i", "pipe:0", "-codec:a", "libmp3lame",
        "-b:a", "96k", "-f", "mp3", "pipe:1",
    ]
    process = subprocess.run(
        command, input=wav_bytes, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=120, check=False,
    )
    if process.returncode != 0 or not process.stdout:
        raise RuntimeError("FFmpeg MP3 encoding failed")
    return process.stdout
