"""CPU-only Russian Silero, using a trusted locally installed model."""
import io
import re
import subprocess
import threading
import wave
import xml.etree.ElementTree as ET

_lock = threading.Lock()
_model = None
_loaded_path = None


def split_plain(text, limit=700):
    rest = text.strip()
    while rest:
        if len(rest) <= limit:
            yield rest
            break
        sentences = [m.end() for m in re.finditer(r"[.!?…]\s+", rest[:limit+1]) if 150 <= m.end() <= limit]
        spaces = [m.end() for m in re.finditer(r"\s+", rest[:limit+1]) if m.end() <= limit]
        cut = (sentences or spaces or [limit])[-1]
        yield rest[:cut].strip()
        rest = rest[cut:].lstrip()


def validate_ssml(text):
    if len(text) > 2500 or "<!" in text or "<?" in text:
        raise ValueError("SSML: слишком длинный блок или запрещённая конструкция.")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("SSML: проверь закрытие тегов и экранирование символов.") from exc
    if root.tag != "speak":
        raise ValueError("SSML должен начинаться с <speak>.")
    for el in root.iter():
        allowed = {"speak": set(), "p": set(), "s": set(), "break": {"time", "strength"}, "prosody": {"rate", "pitch"}}
        if el.tag not in allowed or set(el.attrib) - allowed[el.tag]:
            raise ValueError("SSML: неподдерживаемый тег или атрибут.")
        if el.tag == "break":
            time = el.get("time")
            if time:
                m = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s)", time)
                if not m or float(m[1]) * (1000 if m[2] == "s" else 1) > 2000:
                    raise ValueError("SSML: одна пауза не должна превышать 2 секунды.")
            if el.get("strength", "medium") not in {"x-weak","weak","medium","strong","x-strong"}:
                raise ValueError("SSML: неверная сила паузы.")
        if el.tag == "prosody":
            if el.get("rate","medium") not in {"x-slow","slow","medium","fast","x-fast"} or el.get("pitch","medium") not in {"x-low","low","medium","high","x-high"}:
                raise ValueError("SSML: неверный темп или высота.")
    if not "".join(root.itertext()).strip():
        raise ValueError("SSML не содержит текста.")
    return text


def synthesize_mp3(text, rate, speaker, model_path, sample_rate=24000,
                   pause_ms=0, ssml=False, auto_stress=True, auto_yo=True):
    global _model, _loaded_path
    import torch
    import imageio_ffmpeg
    pieces = [validate_ssml(text)] if ssml else list(split_plain(text))
    with _lock, torch.inference_mode():
        if _model is None or _loaded_path != model_path:
            torch.set_num_threads(4)
            _model = torch.package.PackageImporter(str(model_path)).load_pickle("tts_models", "model")
            _model.to(torch.device("cpu"))
            _loaded_path = model_path
        pcm = io.BytesIO()
        with wave.open(pcm, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            for piece in pieces:
                args = {"ssml_text" if ssml else "text": piece}
                audio = _model.apply_tts(**args, speaker=speaker, sample_rate=sample_rate,
                                         put_accent=auto_stress, put_yo=auto_yo)
                wav.writeframes((audio.detach().cpu().clamp(-1, 1)*32767).to(torch.int16).numpy().tobytes())
            if pause_ms:
                wav.writeframes(b"\x00\x00" * int(sample_rate * pause_ms / 1000))
    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin",
         "-f", "wav", "-i", "pipe:0", "-af", f"atempo={1+rate/100:.2f}",
         "-codec:a", "libmp3lame", "-b:a", "128k" if sample_rate == 48000 else "96k",
         "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"],
        input=pcm.getvalue(), capture_output=True, timeout=120, check=True)
    if not result.stdout:
        raise RuntimeError("Empty MP3")
    return result.stdout
