"""Parallel cloud worker: one approved topic, one GitHub runner per shot (worker.yml).

  python -m pipeline.farm_worker plan   --dir job            # claim topic, write shot list, time it to the voice
  python -m pipeline.farm_worker shot   --dir job --i 3      # render shot 3 → job/clips/<key>.mp4
  python -m pipeline.farm_worker finish --dir job            # clips → shot cache → film.produce → upload for review
  python -m pipeline.farm_worker fail   --dir job --error "…"
Shots are cached by content hash, so `finish` only stitches what the shot runners made (and renders any it lacks)."""
import argparse, json, os, shutil, tempfile
from pathlib import Path
from . import aphelion, film
from .worker import make_3d_fields

QUALITY = os.environ.get("STUDIO_QUALITY", "draft")


def _shots(spec: dict) -> list[dict]:
    spec = film.validate(json.loads(json.dumps(spec)))
    with tempfile.TemporaryDirectory() as tmp:
        film.voice_for(spec["shots"], Path(tmp), "narrator")  # sets each shot's duration from its voice line
    return [{k: v for k, v in s.items() if not k.startswith("_")} for s in spec["shots"]]


def plan(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    t = aphelion.post("/api/studio/next")["topic"]
    if not t:
        (d / "shots.json").write_text("[]"); print("nothing approved"); return
    film.log(f"▶ topic #{t['id']}: {t['topic']}")
    (d / "topic.json").write_text(json.dumps(t))
    try:
        brief = t["topic"] + (f". Hook idea: {t['hook']}" if t.get("hook") else "") + (f". Angle: {t['angle']}" if t.get("angle") else "")
        spec = film.write(brief, t.get("feedback", ""))
        (d / "spec.json").write_text(json.dumps(spec))
        (d / "shots.json").write_text(json.dumps(_shots(spec)))
    except Exception as e:
        fail(d, f"{type(e).__name__}: {e}"); raise


def shot(d: Path, i: int):
    s = json.loads((d / "shots.json").read_text())[i]
    clip = film.render_shot(s, QUALITY)
    (d / "clips").mkdir(exist_ok=True); shutil.copy(clip, d / "clips" / clip.name)


def finish(d: Path):
    t = json.loads((d / "topic.json").read_text())
    film.CACHE.mkdir(parents=True, exist_ok=True)
    for c in (d / "clips").glob("*.mp4") if (d / "clips").exists() else []:
        shutil.copy(c, film.CACHE / c.name)
    try:
        out = film.produce(json.loads((d / "spec.json").read_text()), quality=QUALITY)
        aphelion.upload_video(t["id"], out, make_3d_fields(out, t["topic"]))
        film.log(f"✔ uploaded #{t['id']} for review")
    except Exception as e:
        fail(d, f"{type(e).__name__}: {e}"); raise


def fail(d: Path, error: str):
    p = d / "topic.json"
    if p.exists():
        aphelion.post(f"/api/studio/topics/{json.loads(p.read_text())['id']}/fail", {"error": error[:1500]})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["plan", "shot", "finish", "fail"])
    ap.add_argument("--dir", type=Path, default=Path("job")); ap.add_argument("--i", type=int, default=0)
    ap.add_argument("--error", default="a render runner failed"); a = ap.parse_args()
    {"plan": lambda: plan(a.dir), "shot": lambda: shot(a.dir, a.i), "finish": lambda: finish(a.dir),
     "fail": lambda: fail(a.dir, a.error)}[a.cmd]()


if __name__ == "__main__":
    main()
