"""Thin YouTube Data API v3 client with a quota counter. Key: YOUTUBE_API_KEY (studio/.env or env)."""
from __future__ import annotations
import json, os, re, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COST = {"search": 100, "videos": 1, "channels": 1}


def _key() -> str:
    k = os.environ.get("YOUTUBE_API_KEY")
    env = ROOT / ".env"
    if not k and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("YOUTUBE_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"\'')
    if not k:
        raise SystemExit("Set YOUTUBE_API_KEY in studio/.env")
    return k


class YT:
    def __init__(self, budget: int = 9000):
        self.key, self.used, self.budget = _key(), 0, budget

    def _get(self, ep: str, **params):
        if self.used + COST[ep] > self.budget:
            raise RuntimeError(f"quota budget reached ({self.used}/{self.budget})")
        params["key"] = self.key
        url = f"https://www.googleapis.com/youtube/v3/{ep}?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=30) as r:
            self.used += COST[ep]
            return json.loads(r.read())

    def search_shorts(self, q: str, published_after: str, lang: str | None = None, region: str | None = None, pages: int = 1) -> list[str]:
        ids, token = [], None
        for _ in range(pages):
            p = dict(part="id", q=q, type="video", videoDuration="short", order="viewCount", maxResults=50, publishedAfter=published_after)
            if lang: p["relevanceLanguage"] = lang
            if region: p["regionCode"] = region
            if token: p["pageToken"] = token
            d = self._get("search", **p)
            ids += [i["id"]["videoId"] for i in d.get("items", [])]
            token = d.get("nextPageToken")
            if not token:
                break
        return ids

    def videos(self, ids: list[str]) -> list[dict]:
        out = []
        for i in range(0, len(ids), 50):
            out += self._get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]), maxResults=50).get("items", [])
        return out

    def channels(self, ids: list[str]) -> dict[str, dict]:
        out = {}
        for i in range(0, len(ids), 50):
            for c in self._get("channels", part="snippet,statistics", id=",".join(ids[i:i + 50])).get("items", []):
                out[c["id"]] = c
        return out


def seconds(iso: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s
