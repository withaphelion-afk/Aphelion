"""YouTube Shorts publisher (YouTube Data API v3, resumable upload).

One channel per deployment, authorised once with `python -m backend.youtube_auth`,
which prints a refresh token for YOUTUBE_REFRESH_TOKEN. A vertical video under
3 minutes is classified as a Short by YouTube automatically; "#Shorts" in the
title/description helps it get picked up.

Quota: an upload costs 1,600 of the free 10,000 daily units → ~6 uploads/day.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

from backend.core.publishers.base import Publisher, PublishResult
from backend.utils.config import get_settings
from backend.utils.logger import get_logger

logger = get_logger("social_media_automation.publishers.youtube")

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
MAX_DURATION_SECONDS = 180
MAX_FILE_BYTES = 256 * 1024 ** 3
CHUNK = 8 * 1024 * 1024


def split_caption(caption: str) -> Tuple[str, str, List[str]]:
    """Caption → (title ≤100 chars, description, tags). First line is the title."""
    caption = (caption or "").strip()
    first, _, rest = caption.partition("\n")
    tags = [w.lstrip("#") for w in caption.split() if w.startswith("#") and len(w) > 1]
    title = " ".join(w for w in first.split() if not w.startswith("#")).strip() or "New video"
    if "#shorts" not in caption.lower():
        title = (title[:91] + " #Shorts") if len(title) > 91 else f"{title} #Shorts"
    return title[:100], caption, tags[:15]


class YouTubePublisher(Publisher):
    platform = "youtube"

    def __init__(self, client_id: str, client_secret: str, refresh_token: str, privacy: str = "public", session=None):
        self.client_id, self.client_secret, self.refresh_token = client_id, client_secret, refresh_token
        self.privacy = privacy if privacy in ("public", "unlisted", "private") else "private"
        self.http = session or requests.Session()

    @classmethod
    def from_settings(cls) -> "YouTubePublisher":
        s = get_settings()
        return cls(s.youtube_client_id, s.youtube_client_secret, s.youtube_refresh_token, s.youtube_privacy)

    def is_connected(self) -> bool:
        return bool(self.client_id and self.client_secret and self.refresh_token)

    def connection_status(self) -> dict:
        st = super().connection_status()
        if not st["connected"]:
            st["reason"] = "YouTube is not configured. Set YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET and YOUTUBE_REFRESH_TOKEN (run: python -m backend.youtube_auth)."
        return st

    def validate_media(self, video_path: Path) -> Tuple[bool, str]:
        if not video_path.exists():
            return False, "File does not exist"
        if video_path.suffix.lower() not in (".mp4", ".mov", ".webm"):
            return False, "YouTube accepts .mp4, .mov or .webm here"
        if video_path.stat().st_size > MAX_FILE_BYTES:
            return False, "File too large"
        return True, ""

    # ---- auth ----
    def _access_token(self) -> str:
        r = self.http.post(TOKEN_URL, data={
            "client_id": self.client_id, "client_secret": self.client_secret,
            "refresh_token": self.refresh_token, "grant_type": "refresh_token",
        }, timeout=30)
        if r.status_code != 200:
            raise PermissionError(f"YouTube token refresh failed ({r.status_code}): {r.text[:200]}")
        return r.json()["access_token"]

    # ---- publish ----
    def publish(self, video_path: Path, caption: str = "", thumbnail_path: Optional[Path] = None) -> PublishResult:
        ok, err = self.validate_media(video_path)
        if not ok:
            return PublishResult.failure(err)
        if not self.is_connected():
            return PublishResult.failure(self.connection_status()["reason"])
        try:
            token = self._access_token()
        except PermissionError as e:
            return PublishResult.failure(str(e))
        except requests.RequestException as e:
            return PublishResult.failure(f"YouTube auth network error: {e}", retryable=True)

        title, description, tags = split_caption(caption)
        meta = {
            "snippet": {"title": title, "description": description, "tags": tags, "categoryId": "27"},  # 27 = Education
            "status": {"privacyStatus": self.privacy, "selfDeclaredMadeForKids": False},
        }
        size = video_path.stat().st_size
        try:
            init = self.http.post(
                f"{UPLOAD_URL}?uploadType=resumable&part=snippet,status",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                         "X-Upload-Content-Type": "video/*", "X-Upload-Content-Length": str(size)},
                data=json.dumps(meta), timeout=60,
            )
            if init.status_code != 200 or "Location" not in init.headers:
                return PublishResult.failure(f"YouTube rejected the upload ({init.status_code}): {init.text[:300]}",
                                             retryable=init.status_code >= 500 or init.status_code == 429)
            loc = init.headers["Location"]
            with open(video_path, "rb") as f:
                start = 0
                while start < size:
                    chunk = f.read(CHUNK)
                    end = start + len(chunk) - 1
                    r = self.http.put(loc, data=chunk, timeout=300, headers={
                        "Authorization": f"Bearer {token}", "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {start}-{end}/{size}"})
                    if r.status_code in (200, 201):
                        vid = r.json()["id"]
                        logger.info(f"YouTube upload done: {vid}")
                        return PublishResult.ok(vid, f"https://youtube.com/shorts/{vid}")
                    if r.status_code != 308:
                        return PublishResult.failure(f"YouTube upload failed ({r.status_code}): {r.text[:300]}",
                                                     retryable=r.status_code >= 500)
                    rng = r.headers.get("Range")
                    start = int(rng.split("-")[1]) + 1 if rng else 0
                    f.seek(start)
            return PublishResult.failure("YouTube upload ended without a video id", retryable=True)
        except requests.RequestException as e:
            return PublishResult.failure(f"YouTube network error: {e}", retryable=True)

    def delete(self, platform_post_id: str) -> Tuple[bool, str]:
        try:
            r = self.http.delete(VIDEOS_URL, params={"id": platform_post_id},
                                 headers={"Authorization": f"Bearer {self._access_token()}"}, timeout=30)
        except Exception as e:
            return False, str(e)
        return (True, "") if r.status_code == 204 else (False, f"YouTube delete failed ({r.status_code})")

    # ---- analytics ----
    def fetch_stats(self, video_ids: List[str]) -> Dict[str, dict]:
        """{video_id: {views, likes, comments}} — 1 quota unit per 50 ids."""
        out: Dict[str, dict] = {}
        if not video_ids or not self.is_connected():
            return out
        token = self._access_token()
        for i in range(0, len(video_ids), 50):
            r = self.http.get(VIDEOS_URL, params={"part": "statistics", "id": ",".join(video_ids[i:i + 50])},
                              headers={"Authorization": f"Bearer {token}"}, timeout=30)
            r.raise_for_status()
            for it in r.json().get("items", []):
                s = it.get("statistics", {})
                out[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                                 "comments": int(s.get("commentCount", 0))}
        return out
