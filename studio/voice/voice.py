"""Local voice engine: Kokoro TTS (natural, fast on CPU) + faster-whisper word timings.

speak(text, voice) -> float32 mono @ 24 kHz
words(wav_path)    -> [{word, start, end}] for karaoke captions
Models load once per process and are reused.
"""
from __future__ import annotations
import functools, re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / ".models"
SR = 24_000

# Named presets so scripts say "narrator" instead of model ids. Swap freely.
PRESETS = {
    "narrator": ("am_michael", 1.08),
    "energetic": ("am_puck", 1.15),
    "female": ("af_heart", 1.08),
    "calm": ("bm_george", 1.0),
    "hindi_m": ("hm_omega", 1.05),
    "hindi_f": ("hf_alpha", 1.05),
}


@functools.cache
def _tts():
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))


@functools.cache
def _asr(size: str = "base.en"):
    from faster_whisper import WhisperModel
    try:
        return WhisperModel(size, device="cuda", compute_type="float16")
    except Exception:
        return WhisperModel(size, device="cpu", compute_type="int8")


def _clean(text: str) -> str:
    # Markup (*accent*) is for visuals only; TTS should not see it.
    return re.sub(r"\s+", " ", text.replace("*", "")).strip()


def speak(text: str, voice: str = "narrator") -> np.ndarray:
    vid, speed = PRESETS.get(voice, (voice, 1.08))
    lang = "hi" if vid.startswith("h") else ("en-gb" if vid.startswith("b") else "en-us")
    audio, sr = _tts().create(_clean(text), voice=vid, speed=speed, lang=lang)
    assert sr == SR
    return _trim(np.asarray(audio, dtype=np.float32))


def _trim(a: np.ndarray, thresh: float = 0.01, keep: int = int(0.04 * SR)) -> np.ndarray:
    """Cut leading/trailing silence so scene pacing stays tight."""
    idx = np.where(np.abs(a) > thresh)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - keep): idx[-1] + keep]


def words(wav_path: str | Path, size: str = "base.en") -> list[dict]:
    # Decode via ffmpeg → 16 kHz float array: avoids PyAV version issues inside faster-whisper.
    import subprocess
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav_path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.float32)
    segs, _ = _asr(size).transcribe(audio, word_timestamps=True, vad_filter=False, beam_size=5, language="en" if size.endswith(".en") else None)
    out = []
    for s in segs:
        for w in s.words or []:
            t = w.word.strip()
            if t:
                out.append({"word": t, "start": round(w.start, 3), "end": round(w.end, 3)})
    return out
