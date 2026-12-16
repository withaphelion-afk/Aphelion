"""Serverless clock: EventBridge → Lambda Web Adapter pass-through → POST /events.

EventBridge cannot set headers, so the rule's input carries {"tick_secret": ...}; anything
without the right secret is rejected (the Function URL is public)."""
import hmac
from flask import Blueprint, jsonify, request

from backend.utils.config import get_settings

internal_bp = Blueprint("internal", __name__)


@internal_bp.route("/events", methods=["POST"])
def tick():
    s = get_settings()
    got = str((request.get_json(silent=True) or {}).get("tick_secret", ""))
    if not s.tick_secret or not hmac.compare_digest(got, s.tick_secret):
        return jsonify({"error": "forbidden"}), 403
    from backend.core.scheduler import get_scheduler
    return jsonify(get_scheduler().run_due())
