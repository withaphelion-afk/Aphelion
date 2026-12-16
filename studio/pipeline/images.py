"""Scene pictures: AI image per `img` prompt, cached forever by prompt hash.

Provider: Pollinations (free, no key; free tier = 1 image / ~45s per network, so we pace calls).
Set POLLINATIONS_TOKEN in studio/.env to lift the limit. Swap providers here only.
"""
from __future__ import annotations
import hashlib, os, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "img"
STYLE = ", cinematic, dramatic lighting, ultra detailed, vibrant, vertical composition, no text, no watermark"
GAP = 0 if os.environ.get("POLLINATIONS_TOKEN") else 46
_last = CACHE / ".last"


def _wait():
    if GAP and _last.exists():
        dt = time.time() - _last.stat().st_mtime
        if dt < GAP:
            time.sleep(GAP - dt)


def fetch(prompt: str, seed: int = 7) -> Path | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / (hashlib.md5(f"{prompt}|{seed}".encode()).hexdigest() + ".jpg")
    if out.exists() and out.stat().st_size > 5000:
        return out
    q = urllib.parse.quote(prompt + STYLE)
    url = f"https://image.pollinations.ai/prompt/{q}?width=1080&height=1920&nologo=true&seed={seed}"
    hdr = {"User-Agent": "aphelion-studio"}
    if os.environ.get("POLLINATIONS_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["POLLINATIONS_TOKEN"]
    for attempt in range(10):
        _wait()
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=120).read()
            _last.touch()
            if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n":
                out.write_bytes(data)
                return out
        except Exception as e:  # 402 = rate limit → wait and retry
            _last.touch()
            print(f"  image retry {attempt + 1}: {e}", flush=True)
    return None
