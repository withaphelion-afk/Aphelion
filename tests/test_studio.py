"""Aphelion Studio: topic lifecycle, worker hand-off, ownership, YouTube publisher."""
import os
import subprocess
import tempfile
from unittest.mock import MagicMock

import pytest

API_KEY = "studio-test-key"
H = {"Authorization": f"Bearer {API_KEY}"}


@pytest.fixture
def app(monkeypatch, tmp_path):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setenv("API_ACCESS_KEY", API_KEY)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setenv("REELS_FOLDER", str(tmp_path / "reels"))
    import backend.utils.database as database
    database._db_instance = None
    from backend.app import create_app
    a = create_app()
    a.config["TESTING"] = True
    yield a
    database._db_instance = None
    os.unlink(path)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def users(app):
    from backend.models.user import User
    from backend.utils.database import get_session
    db = get_session()
    admin = User(linkedin_sub="a", full_name="Admin", is_active=True, role="admin")
    other = User(linkedin_sub="b", full_name="Other", is_active=True)
    db.add_all([admin, other]); db.commit()
    ids = admin.id, other.id
    db.close()
    return ids


def session_headers(uid):
    from backend.utils.security import make_session_token
    return {"Authorization": f"Bearer {make_session_token(uid)}"}


@pytest.fixture
def mp4(tmp_path):
    p = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=360x640:d=4", "-f", "lavfi",
                    "-i", "anullsrc=r=48000:cl=stereo", "-t", "4", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(p)], check=True)
    return p


def test_scout_topics_are_owned_by_admin_and_deduplicated(client, users):
    body = {"topics": [{"topic": "Why octopuses have 3 hearts", "score": 91}, {"topic": "why octopuses have 3 hearts"}]}
    r = client.post("/api/studio/topics", json=body, headers=H)
    assert r.status_code == 201 and len(r.json["created"]) == 1
    assert client.post("/api/studio/topics", json=body, headers=H).json["created"] == []
    mine = client.get("/api/studio/topics", headers=session_headers(users[0])).json["topics"]
    assert [t["topic"] for t in mine] == ["Why octopuses have 3 hearts"]
    assert client.get("/api/studio/topics", headers=session_headers(users[1])).json["topics"] == []


def test_other_users_cannot_touch_my_topics(client, users):
    tid = client.post("/api/studio/topics", json={"topic": "x"}, headers=H).json["created"][0]["id"]
    assert client.post(f"/api/studio/topics/{tid}/approve", headers=session_headers(users[1])).status_code == 404


def test_full_lifecycle_to_queue_drafts(client, users, mp4):
    me = session_headers(users[0])
    tid = client.post("/api/studio/topics", json={"topic": "Sleep and memory"}, headers=H).json["created"][0]["id"]
    assert client.post("/api/studio/next", headers=H).json["topic"] is None  # not approved yet
    assert client.post(f"/api/studio/topics/{tid}/approve", headers=me).json["status"] == "approved"

    claimed = client.post("/api/studio/next", headers=H).json["topic"]
    assert claimed["id"] == tid and claimed["status"] == "rendering"
    assert client.post("/api/studio/next", headers=H).json["topic"] is None  # claimed exactly once

    with open(mp4, "rb") as f:
        r = client.post(f"/api/studio/topics/{tid}/video", headers=H, content_type="multipart/form-data",
                        data={"file": (f, "v.mp4"), "title": "T", "caption": "Cap #brain", "spec": '{"scenes":[{"type":"hook","say":"hi"}]}'})
    assert r.status_code == 200, r.json
    assert r.json["status"] == "review" and r.json["has_video"]
    assert client.get(f"/api/studio/topics/{tid}/video", headers=me).status_code == 200

    r = client.post(f"/api/studio/topics/{tid}/accept", headers=me, json={"platforms": ["youtube", "linkedin"], "schedule": "manual"})
    assert r.status_code == 200 and r.json["status"] == "accepted"
    assert sorted(p["platform"] for p in r.json["posts"]) == ["linkedin", "youtube"]
    assert all(p["status"] == "draft" for p in r.json["posts"])

    perf = client.get("/api/studio/performance", headers=me).json["items"]
    assert perf[0]["scenes"] == ["hook"] and perf[0]["spoken_hook"] == "hi"


def test_redo_sends_feedback_back_to_worker(client, users, mp4):
    me = session_headers(users[0])
    tid = client.post("/api/studio/topics", json={"topic": "t", "auto_approve": True}, headers=H).json["created"][0]["id"]
    client.post("/api/studio/next", headers=H)
    with open(mp4, "rb") as f:
        client.post(f"/api/studio/topics/{tid}/video", headers=H, content_type="multipart/form-data", data={"file": (f, "v.mp4")})
    r = client.post(f"/api/studio/topics/{tid}/redo", headers=me, json={"feedback": "punchier hook"})
    assert r.json["status"] == "approved" and r.json["feedback"] == "punchier hook"
    assert client.post("/api/studio/next", headers=H).json["topic"]["feedback"] == "punchier hook"


def test_failures_retry_then_park(client, users):
    tid = client.post("/api/studio/topics", json={"topic": "t", "auto_approve": True}, headers=H).json["created"][0]["id"]
    statuses = []
    for _ in range(3):
        client.post("/api/studio/next", headers=H)
        statuses.append(client.post(f"/api/studio/topics/{tid}/fail", headers=H, json={"error": "boom"}).json["status"])
    assert statuses == ["approved", "approved", "failed"]


def test_accept_requires_a_video(client, users):
    tid = client.post("/api/studio/topics", json={"topic": "t"}, headers=H).json["created"][0]["id"]
    assert client.post(f"/api/studio/topics/{tid}/accept", headers=session_headers(users[0])).status_code == 409


# ---------------- YouTube publisher ----------------

def test_split_caption_adds_shorts_and_tags():
    from backend.core.publishers.youtube import split_caption
    title, desc, tags = split_caption("Your brain deletes 90% #brain #memory\nmore text")
    assert title == "Your brain deletes 90% #Shorts" and tags == ["brain", "memory"] and desc.startswith("Your brain")


def test_youtube_resumable_upload(tmp_path):
    from backend.core.publishers.youtube import YouTubePublisher
    v = tmp_path / "v.mp4"; v.write_bytes(b"x" * 1000)
    http = MagicMock()
    http.post.side_effect = [MagicMock(status_code=200, json=lambda: {"access_token": "at"}),
                             MagicMock(status_code=200, headers={"Location": "https://up/loc"})]
    http.put.return_value = MagicMock(status_code=200, json=lambda: {"id": "abc123"})
    r = YouTubePublisher("id", "sec", "rt", session=http).publish(v, "Hi #x")
    assert r.success and r.platform_post_id == "abc123" and r.url.endswith("/shorts/abc123")
    assert http.put.call_args.kwargs["headers"]["Content-Range"] == "bytes 0-999/1000"


def test_youtube_not_configured_is_honest(tmp_path):
    from backend.core.publishers.youtube import YouTubePublisher
    v = tmp_path / "v.mp4"; v.write_bytes(b"x")
    p = YouTubePublisher("", "", "")
    assert not p.is_connected() and "YOUTUBE_REFRESH_TOKEN" in p.publish(v).error


def test_registry_knows_youtube():
    from backend.core.publishers import get_publisher
    assert get_publisher(None, "youtube").platform == "youtube"


def test_claude_cli_provider_selected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "claude-cli")
    from backend.ai.llm_provider import get_provider, ClaudeCliProvider
    import backend.utils.config as cfg
    if hasattr(cfg.get_settings, "cache_clear"):
        cfg.get_settings.cache_clear()
    assert isinstance(get_provider(), ClaudeCliProvider)


def test_next_slot_picks_evening_ist_and_skips_taken():
    from datetime import datetime, timezone
    from backend.api.studio_routes import next_slot, IST
    db = MagicMock(); db.query.return_value.filter.return_value.all.return_value = []
    now = datetime(2026, 12, 16, 6, 0, tzinfo=timezone.utc)  # 11:30 IST
    t = next_slot(db, "youtube", now).astimezone(IST)
    assert (t.hour, t.minute, t.day) == (18, 0, 16)
    db.query.return_value.filter.return_value.all.return_value = [MagicMock(scheduled_time=next_slot(db, "youtube", now))]
    t2 = next_slot(db, "youtube", now).astimezone(IST)
    assert (t2.hour, t2.minute) == (18, 30)
