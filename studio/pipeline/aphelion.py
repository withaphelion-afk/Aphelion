"""Tiny client for the Aphelion backend's Studio API. Config: studio/.env
    APHELION_URL=http://localhost:5000
    APHELION_API_KEY=<same value as API_ACCESS_KEY in the backend .env>
"""
from __future__ import annotations
import json, os, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env() -> dict:
    env = {}
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env | {k: v for k, v in os.environ.items() if k.startswith("APHELION_")}


CFG = _env()
URL = CFG.get("APHELION_URL", "http://localhost:5000").rstrip("/")
KEY = CFG.get("APHELION_API_KEY", "")


def _req(method: str, path: str, body: bytes | None = None, ctype: str = "application/json", timeout=600):
    if not KEY:
        raise SystemExit("Set APHELION_API_KEY in studio/.env (same as API_ACCESS_KEY in the backend .env)")
    req = urllib.request.Request(URL + path, data=body, method=method,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Aphelion {method} {path} → {e.code}: {e.read()[:300]!r}")


def post(path: str, data: dict | None = None):
    return _req("POST", path, json.dumps(data or {}).encode())


def get(path: str):
    return _req("GET", path)


def upload_video(topic_id: int, video: Path, fields: dict):
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="video.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode()
                 + video.read_bytes() + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return _req("POST", f"/api/studio/topics/{topic_id}/video", b"".join(parts), f"multipart/form-data; boundary={b}")
