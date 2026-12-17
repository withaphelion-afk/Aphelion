"""Render worker: claims approved topics from Aphelion, makes the video, uploads it for your review.

  python -m pipeline.worker            # loop forever (poll every 30s)
  python -m pipeline.worker --once     # process what's queued, then exit (for cron)
"""
import argparse, json, os, time, traceback
from . import aphelion
from .make import produce, log

# STUDIO_ENGINE=3d → Blender film (Claude shot list → 3D shots); 2d → the image/Remotion pipeline.
ENGINE = os.environ.get("STUDIO_ENGINE", "2d")
QUALITY = os.environ.get("STUDIO_QUALITY", "preview")


def make_3d_fields(out, fallback_title: str) -> dict:
    meta = json.loads((out.parent / "meta.json").read_text())
    tags = " ".join(meta.get("hashtags") or [])
    return {"title": meta.get("title") or fallback_title, "caption": f"{meta.get('description') or ''}\n\n{tags}".strip(),
            "spec": (out.parent / "spec.json").read_text()}


def make_3d(brief: str, feedback: str):
    from . import film
    out = film.produce(film.write(brief, feedback), quality=QUALITY)
    return out, make_3d_fields(out, brief)


def run_one() -> bool:
    t = aphelion.post("/api/studio/next")["topic"]
    if not t:
        return False
    log(f"▶ topic #{t['id']}: {t['topic']}" + (f"  (notes: {t['feedback']})" if t.get("feedback") else ""))
    try:
        brief = t["topic"] + (f". Hook idea: {t['hook']}" if t.get("hook") else "") + (f". Angle: {t['angle']}" if t.get("angle") else "")
        if ENGINE == "3d":
            video, fields = make_3d(brief, t.get("feedback", ""))
        else:
            run = produce(brief, feedback=t.get("feedback", ""), key=t["topic"])
            spec = json.loads((run / "spec.json").read_text())
            slim = {k: v for k, v in spec.items() if k not in ("captions",)}
            video, fields = run / "video.mp4", {"title": spec.get("title") or t["topic"],
                                                "caption": spec.get("caption") or "", "spec": json.dumps(slim)}
        aphelion.upload_video(t["id"], video, fields)
        log(f"✔ uploaded #{t['id']} for review")
    except Exception as e:
        traceback.print_exc()
        aphelion.post(f"/api/studio/topics/{t['id']}/fail", {"error": f"{type(e).__name__}: {e}"[:1500]})
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--every", type=int, default=30)
    ap.add_argument("--max", type=int, default=0, help="stop after N topics (0 = no limit)")
    a = ap.parse_args()
    log(f"worker → {aphelion.URL} · engine {ENGINE} · quality {QUALITY}")
    done = 0
    while not (a.max and done >= a.max):
        try:
            did = run_one()
            done += did
        except Exception as e:  # backend down etc. — keep the loop alive
            log(f"⚠ {e}"); did = False
        if not did:
            if a.once:
                return
            time.sleep(a.every)


if __name__ == "__main__":
    main()
