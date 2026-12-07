"""Standalone CPU ONNX inference; stock Russian eSpeak frontend (experimental)."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
from speech_paths import DATA, VOICES
ASSETS = VOICES / "kokoro-ru"

def phoneme_parts(text, g2p, vocab):
    pending = [text.strip()]
    while pending:
        piece = pending.pop(0)
        ipa, _ = g2p(piece)
        ipa = ipa.strip()
        if len(ipa) > 500:
            mid = len(piece) // 2
            cuts = [m.end() for m in re.finditer(r"\s+", piece) if 0 < m.end() < len(piece)]
            cut = min(cuts, key=lambda x: abs(x-mid)) if cuts else mid
            if not cut:
                raise ValueError("Phoneme sequence too long")
            pending[:0] = [piece[:cut].strip(), piece[cut:].strip()]
            continue
        if not ipa:
            continue
        unknown = set(ipa) - set(vocab)
        if unknown:
            raise ValueError("Unsupported phoneme symbols: " + repr(unknown))
        yield ipa

def generate(request, output):
    import numpy as np
    import onnxruntime as ort
    import imageio_ffmpeg
    from misaki.espeak import EspeakG2P
    speaker = request["speaker"]
    if speaker not in {"sveta", "masha", "dima"}:
        raise ValueError("Unknown voice")
    vocab = json.loads((ASSETS / "config.json").read_text(encoding="utf-8"))["vocab"]
    style = np.fromfile(ASSETS / "voices" / (speaker + ".bin"), dtype=np.float32).reshape(510, 256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    model = "model_dima_quantized.onnx" if speaker == "dima" else "model_quantized.onnx"
    session = ort.InferenceSession(str(ASSETS / "onnx" / model), sess_options=options, providers=["CPUExecutionProvider"])
    g2p = EspeakG2P(language="ru")
    chunks = []
    for ipa in phoneme_parts(request["text"], g2p, vocab):
        ids = [vocab[c] for c in ipa]
        wave = session.run(None, {"input_ids": np.array([[0, *ids, 0]], dtype=np.int64),
            "style": style[len(ipa)-1][None],
            "speed": np.array([1 + request["rate"]/100], dtype=np.float32)})[0]
        chunks.append(np.asarray(wave, dtype=np.float32).reshape(-1))
    if not chunks:
        raise ValueError("Empty audio")
    samples = np.concatenate(chunks)
    if not np.isfinite(samples).all():
        raise ValueError("Invalid audio samples")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-y", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "pipe:0",
        "-codec:a", "libmp3lame", "-b:a", "96k", "-write_xing", "0", "-id3v2_version", "0", str(output)],
        input=samples.tobytes(), check=True, timeout=120)

if __name__ == "__main__":
    generate(json.load(sys.stdin), Path(sys.argv[1]))
