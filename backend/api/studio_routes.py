"""Aphelion Studio API.

Humans (session token) act on their own topics from the /studio page.
The studio worker (API_ACCESS_KEY) acts for STUDIO_OWNER_USER_ID, or the first admin.

  GET  /api/studio/topics?status=a,b        list
  POST /api/studio/topics                   {topics:[{topic,hook,angle,source,score}]}  (scout)
  POST /api/studio/topics/<id>/approve      {feedback?}
  POST /api/studio/topics/<id>/reject
  POST /api/studio/topics/<id>/redo         {feedback}  re-render with notes
  POST /api/studio/topics/<id>/accept       {platforms:[...], caption?}  → Post drafts in the Queue
  GET  /api/studio/topics/<id>/video        mp4 for the review player
  POST /api/studio/next                     worker: claim one approved topic (→ rendering)
  POST /api/studio/topics/<id>/video        worker: multipart file + title/caption/spec (→ review)
  POST /api/studio/topics/<id>/fail         worker: {error}
  POST /api/studio/metrics/refresh          pull YouTube stats into posts
  GET  /api/studio/performance              accepted topics + their post stats (learning loop)
"""
from __future__ import annotations

import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Blueprint, jsonify, request, send_file

from backend.core.publishers import get_publisher, SUPPORTED_PLATFORMS
from backend.core.reel_manager import get_reel_manager
from backend.models.audit import record as audit
from backend.models.post import Post, PostStatus
from backend.models.studio import StudioStatus as S, StudioTopic
from backend.models.user import User
from backend.utils.config import get_settings
from backend.utils.database import get_session
from backend.utils.logger import get_logger
from backend.utils.security import current_user

studio_bp = Blueprint("studio", __name__, url_prefix="/api/studio")
logger = get_logger("social_media_automation.studio")
MAX_ATTEMPTS = 3


def _owner(db):
    """The user this request acts for: the signed-in human, or the studio owner for machine calls."""
    u = current_user()
    if u is not None:
        return db.query(User).filter(User.id == u.id).first()
    oid = get_settings().studio_owner_user_id
    q = db.query(User)
    if oid:
        return q.filter(User.id == oid).first()
    owner_email = (get_settings().owner_email or "").strip().lower()
    if owner_email:  # owner login set up: studio content belongs to that account, even before its first sign-in
        u = q.filter(User.email == owner_email).order_by(User.id).first()
        if u is None:
            u = User(email=owner_email, full_name="Owner", role=User.ROLE_ADMIN, is_active=True)
            db.add(u)
            db.commit()
        return u
    return q.filter(User.role == "admin").order_by(User.id).first() or q.order_by(User.id).first()


def _topic(db, owner, tid):
    return db.query(StudioTopic).filter(StudioTopic.id == tid, StudioTopic.user_id == owner.id).first()


def _with_posts(db, t: StudioTopic) -> dict:
    posts = db.query(Post).filter(Post.id.in_(t.post_ids)).all() if t.post_ids else []
    return t.to_dict([{"id": p.id, "platform": p.platform, "status": p.status, "url": p.video_url,
                       "views": p.views, "likes": p.likes, "comments": p.comments} for p in posts])


def _guard(fn):
    """Open a session, resolve the owner, close the session; handlers get (db, owner, ...)."""
    def wrapper(*a, **kw):
        db = get_session()
        try:
            owner = _owner(db)
            if owner is None:
                return jsonify({"error": "No studio owner. Sign in once, or set STUDIO_OWNER_USER_ID."}), 409
            if getattr(owner, "is_guest", False):
                return jsonify({"error": "Guest accounts cannot use Studio."}), 403
            return fn(db, owner, *a, **kw)
        finally:
            db.close()
    wrapper.__name__ = fn.__name__
    return wrapper


def _transition(db, owner, tid, allowed: tuple, to: str, **fields):
    t = _topic(db, owner, tid)
    if t is None:
        return jsonify({"error": "Topic not found"}), 404
    if t.status not in allowed:
        return jsonify({"error": f"Cannot do that while the topic is '{t.status}'"}), 409
    t.status = to
    for k, v in fields.items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return jsonify(_with_posts(db, t))


@studio_bp.route("/topics", methods=["GET"])
@_guard
def list_topics(db, owner):
    q = db.query(StudioTopic).filter(StudioTopic.user_id == owner.id)
    st = [s for s in (request.args.get("status") or "").split(",") if s]
    if st:
        q = q.filter(StudioTopic.status.in_(st))
    rows = q.order_by(StudioTopic.updated_at.desc()).limit(200).all()
    return jsonify({"topics": [_with_posts(db, t) for t in rows]})


@studio_bp.route("/topics", methods=["POST"])
@_guard
def create_topics(db, owner):
    body = request.get_json(silent=True) or {}
    items = body.get("topics") or ([body] if body.get("topic") else [])
    existing = {r[0].strip().lower() for r in db.query(StudioTopic.topic).filter(StudioTopic.user_id == owner.id).all()}
    made = []
    for it in items[:50]:
        text = str(it.get("topic") or "").strip()
        if not text or text.lower() in existing:
            continue  # scouts re-run daily; never propose the same topic twice
        existing.add(text.lower())
        t = StudioTopic(user_id=owner.id, topic=text[:2000], hook=str(it.get("hook") or "")[:300],
                        angle=str(it.get("angle") or ""), source=str(it.get("source") or "")[:300],
                        score=float(it["score"]) if isinstance(it.get("score"), (int, float)) else None,
                        status=S.APPROVED if body.get("auto_approve") else S.PROPOSED)
        db.add(t)
        made.append(t)
    db.commit()
    return jsonify({"created": [t.to_dict() for t in made]}), 201


@studio_bp.route("/topics/<int:tid>/approve", methods=["POST"])
@_guard
def approve(db, owner, tid):
    fb = (request.get_json(silent=True) or {}).get("feedback", "")
    return _transition(db, owner, tid, (S.PROPOSED, S.REJECTED, S.FAILED), S.APPROVED, feedback=fb, error=None)


@studio_bp.route("/topics/<int:tid>/reject", methods=["POST"])
@_guard
def reject(db, owner, tid):
    return _transition(db, owner, tid, (S.PROPOSED, S.APPROVED, S.REVIEW, S.FAILED), S.REJECTED)


@studio_bp.route("/topics/<int:tid>/redo", methods=["POST"])
@_guard
def redo(db, owner, tid):
    fb = (request.get_json(silent=True) or {}).get("feedback", "").strip()
    return _transition(db, owner, tid, (S.REVIEW, S.FAILED), S.APPROVED, feedback=fb, error=None, attempts=0)


@studio_bp.route("/topics/<int:tid>/accept", methods=["POST"])
@_guard
def accept(db, owner, tid):
    body = request.get_json(silent=True) or {}
    platforms = [p for p in (body.get("platforms") or ["youtube"]) if p in SUPPORTED_PLATFORMS]
    if not platforms:
        return jsonify({"error": f"Choose at least one of: {', '.join(SUPPORTED_PLATFORMS)}"}), 400
    t = _topic(db, owner, tid)
    if t is None:
        return jsonify({"error": "Topic not found"}), 404
    if t.status != S.REVIEW or not t.video_path or not Path(t.video_path).exists():
        return jsonify({"error": "There is no rendered video waiting for review."}), 409
    caption = (body.get("caption") or t.caption or t.title or t.topic).strip()
    ids = []
    for p in platforms:  # one Post per platform: publish/schedule act on a single platform each
        post = Post(user_id=owner.id, video_path=t.video_path, caption=caption, platform=p, status=PostStatus.DRAFT,
                    post_metadata={"studio_topic_id": t.id, "title": t.title})
        db.add(post)
        db.flush()
        ids.append(post.id)
    t.status, t.post_ids = S.ACCEPTED, ids
    audit(db, action="studio.accepted", actor=owner, target=f"studio_topic:{t.id}", detail=",".join(platforms),
          ip_address=request.remote_addr)
    db.commit()
    if body.get("schedule", "auto") == "auto":  # approved = goes out at the next best slot, no extra click
        _auto_schedule(db, owner, ids)
    db.refresh(t)
    return jsonify(_with_posts(db, t))


IST = timezone(timedelta(hours=5, minutes=30))
# Research (docs/VIRAL_RESEARCH.md): 1M+ Shorts cluster at 17:00–20:00 IST, peak 18:00.
SLOTS = [(18, 0), (18, 30), (17, 30), (19, 0), (19, 30), (20, 0)]


def next_slot(db, platform: str, now: datetime | None = None) -> datetime:
    """Next free evening slot (IST) for this platform; one post per slot, spills to the next day."""
    now = now or datetime.now(timezone.utc)
    taken = {p.scheduled_time.replace(tzinfo=timezone.utc) if p.scheduled_time.tzinfo is None else p.scheduled_time
             for p in db.query(Post).filter(Post.platform == platform, Post.status == PostStatus.SCHEDULED,
                                            Post.scheduled_time.isnot(None)).all()}
    day = now.astimezone(IST).date()
    for d in range(60):
        for h, m in SLOTS:
            t = datetime(day.year, day.month, day.day, h, m, tzinfo=IST) + timedelta(days=d)
            tu = t.astimezone(timezone.utc)
            if tu > now + timedelta(minutes=10) and all(abs((tu - x).total_seconds()) > 60 for x in taken):
                return tu
    return now + timedelta(hours=1)


def _auto_schedule(db, owner, ids):
    """Schedule each accepted post at the next best slot. Returns {post_id: iso time}."""
    from backend.core.scheduler import get_scheduler
    out = {}
    for pid in ids:
        post = db.get(Post, pid)
        when = next_slot(db, post.platform)
        if get_scheduler().schedule_post(owner, pid, when):
            out[pid] = when.isoformat()
            db.expire_all()
    return out


@studio_bp.route("/topics/<int:tid>/video", methods=["GET"])
@_guard
def video(db, owner, tid):
    t = _topic(db, owner, tid)
    if t is None or not t.video_path or not Path(t.video_path).exists():
        return jsonify({"error": "No video"}), 404
    return send_file(t.video_path, mimetype="video/mp4", conditional=True)


# ---------------- worker endpoints ----------------

@studio_bp.route("/next", methods=["POST"])
@_guard
def claim_next(db, owner):
    """Claim the oldest approved topic. Also re-queues renders stuck > 1h (worker crashed)."""
    from datetime import timedelta
    from backend.utils.timeutil import utcnow
    stale = db.query(StudioTopic).filter(StudioTopic.user_id == owner.id, StudioTopic.status == S.RENDERING,
                                         StudioTopic.updated_at < utcnow() - timedelta(hours=1)).all()
    for s in stale:
        s.status = S.APPROVED
    t = (db.query(StudioTopic).filter(StudioTopic.user_id == owner.id, StudioTopic.status == S.APPROVED)
         .order_by(StudioTopic.updated_at.asc()).first())
    if t is None:
        db.commit()
        return jsonify({"topic": None})
    t.status, t.attempts = S.RENDERING, (t.attempts or 0) + 1
    db.commit()
    db.refresh(t)
    return jsonify({"topic": t.to_dict()})


@studio_bp.route("/topics/<int:tid>/video", methods=["POST"])
@_guard
def upload_video(db, owner, tid):
    t = _topic(db, owner, tid)
    if t is None:
        return jsonify({"error": "Topic not found"}), 404
    if t.status != S.RENDERING:
        return jsonify({"error": f"Topic is '{t.status}', not rendering"}), 409
    f = request.files.get("file")
    if f is None:
        return jsonify({"error": "file required"}), 400
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"studio_{t.id}.mp4"
        f.save(src)
        ok, dest, err = get_reel_manager().upload_reel(src, owner.id)
    if not ok:
        t.status, t.error = S.FAILED, f"Upload rejected: {err}"
        db.commit()
        return jsonify({"error": err}), 400
    form = request.form
    t.video_path, t.status, t.error = str(dest), S.REVIEW, None
    t.title = (form.get("title") or t.title or "")[:300]
    t.caption = form.get("caption") or t.caption
    if form.get("spec"):
        try:
            t.spec = json.loads(form["spec"])
        except ValueError:
            pass
    db.commit()
    db.refresh(t)
    return jsonify(t.to_dict())


@studio_bp.route("/topics/<int:tid>/fail", methods=["POST"])
@_guard
def fail(db, owner, tid):
    t = _topic(db, owner, tid)
    if t is None:
        return jsonify({"error": "Topic not found"}), 404
    err = str((request.get_json(silent=True) or {}).get("error") or "render failed")[:2000]
    # Transient failures retry automatically; after MAX_ATTEMPTS it waits for you.
    t.status = S.APPROVED if (t.attempts or 0) < MAX_ATTEMPTS else S.FAILED
    t.error = err
    db.commit()
    return jsonify(t.to_dict())


# ---------------- learning loop ----------------

@studio_bp.route("/metrics/refresh", methods=["POST"])
@_guard
def refresh_metrics(db, owner):
    posts = db.query(Post).filter(Post.user_id == owner.id, Post.platform == "youtube", Post.status == PostStatus.POSTED).all()
    ids = {(p.post_metadata or {}).get("youtube_id"): p for p in posts if (p.post_metadata or {}).get("youtube_id")}
    pub = get_publisher(owner, "youtube")
    if not pub.is_connected():
        return jsonify({"error": pub.connection_status().get("reason")}), 409
    try:
        stats = pub.fetch_stats(list(ids))
    except Exception as e:
        return jsonify({"error": f"YouTube stats failed: {e}"}), 502
    for vid, s in stats.items():
        ids[vid].update_analytics(s["views"], s["likes"], s["comments"], 0)
    db.commit()
    return jsonify({"updated": len(stats)})


@studio_bp.route("/performance", methods=["GET"])
@_guard
def performance(db, owner):
    rows = db.query(StudioTopic).filter(StudioTopic.user_id == owner.id, StudioTopic.status.in_([S.ACCEPTED, S.REJECTED])).all()
    out = []
    for t in rows:
        d = _with_posts(db, t)
        out.append({"topic": t.topic, "hook": t.hook, "title": t.title, "status": t.status, "feedback": t.feedback,
                    "scenes": [s.get("type") for s in (t.spec or {}).get("scenes", [])],
                    "spoken_hook": ((t.spec or {}).get("scenes") or [{}])[0].get("say"),
                    "posts": d["posts"]})
    return jsonify({"items": out})
