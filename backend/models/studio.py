"""Aphelion Studio: a topic's whole life, from trend signal to published post.

    proposed ─approve→ approved ─worker claims→ rendering ─upload→ review ─accept→ accepted (Post drafts created)
        └reject→ rejected            ↑               └fail→ failed      └redo (with feedback)→ approved
                                     └──────────── retry ──────────────┘
"""
from sqlalchemy import Column, Integer, String, Float, Text, JSON, DateTime, ForeignKey

from backend.utils.database import Base
from backend.utils.timeutil import utcnow


class StudioStatus:
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    RENDERING = "rendering"
    REVIEW = "review"
    ACCEPTED = "accepted"
    FAILED = "failed"
    ALL = (PROPOSED, APPROVED, REJECTED, RENDERING, REVIEW, ACCEPTED, FAILED)


class StudioTopic(Base):
    __tablename__ = "studio_topics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    topic = Column(Text, nullable=False)
    hook = Column(String(300), default="")
    angle = Column(Text, default="")
    source = Column(String(300), default="")
    score = Column(Float, nullable=True)

    status = Column(String(30), default=StudioStatus.PROPOSED, index=True, nullable=False)
    feedback = Column(Text, default="")  # your notes for a re-render
    attempts = Column(Integer, default=0)
    error = Column(Text, nullable=True)

    # Filled by the render worker
    title = Column(String(300), nullable=True)
    caption = Column(Text, nullable=True)
    video_path = Column(String(500), nullable=True)
    spec = Column(JSON, nullable=True)

    post_ids = Column(JSON, default=list)  # Post rows created on accept

    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    def to_dict(self, posts: list | None = None) -> dict:
        return {
            "id": self.id, "topic": self.topic, "hook": self.hook, "angle": self.angle, "source": self.source,
            "score": self.score, "status": self.status, "feedback": self.feedback or "", "attempts": self.attempts or 0,
            "error": self.error, "title": self.title, "caption": self.caption, "has_video": bool(self.video_path),
            "post_ids": self.post_ids or [], "posts": posts or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
