"""Optional CPU-only Russian Silero model; never loaded on Render."""
import io
import re
import subprocess
import threading
import wave

_lock = threading.Lock()
_model = None


def synthesize_mp3(text, rate, speaker, model_path):
    global _model
    import torch
    import imageio_ffmpeg
    with _lock, torch.inference_mode():
        if _model is None:
            torch.set_num_threads(4)
            _model = torch.package.PackageImporter(str(model_path)).load_pickle("tts_models", "model")
            _model.to(torch.device("cpu"))
        # Keep individual calls short, preserve every character.
        rest = text.strip()
        pieces = []
        while rest:
            if len(rest) <= 700:
                pieces.append(rest)
                break
            boundary = [m.end() for m in re.finditer(r"[.!?…]\s+|\s+", rest[:701]) if 300 <= m.end() <= 700]
            cut = boundary[-1] if boundary else 700
            pieces.append(rest[:cut].strip())
            rest = rest[cut:].lstrip()
        pcm = io.BytesIO()
        with wave.open(pcm, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            for piece in pieces:
                audio = _model.apply_tts(text=piece, speaker=speaker, sample_rate=24000, put_accent=True, put_yo=True)
                wav.writeframes((audio.detach().cpu().clamp(-1, 1)*32767).to(torch.int16).numpy().tobytes())
    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin",
         "-f", "wav", "-i", "pipe:0", "-af", f"atempo={1+rate/100:.2f}",
         "-codec:a", "libmp3lame", "-b:a", "96k", "-f", "mp3", "pipe:1"],
        input=pcm.getvalue(), capture_output=True, timeout=120, check=True)
    if not result.stdout:
        raise RuntimeError("Empty MP3")
    return result.stdout
