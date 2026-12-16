"""Split a shot's frames across N workers (laptop, GitHub Actions matrix, spot GPUs), then stitch.

  python -m pipeline.chunks plan  data/shots/x.json --workers 20      → prints frame ranges (JSON)
  python -m pipeline.chunks render data/shots/x.json --range 1-45 --quality final4k
  python -m pipeline.chunks stitch runs/3d/x --fps 30                 → runs/3d/x/x.mp4
Frames are plain PNGs named by frame number, so any worker can render any range and a retry only redoes its range."""
import argparse, json, math, subprocess, sys
from pathlib import Path
from . import blender as B


def frames_of(shot):
    fps = shot.get("fps", 30)
    if "duration" in shot:
        return int(round(shot["duration"] * fps))
    return int(round(sum(p[1] for a in shot.get("actors", []) for p in a.get("perform", [])) * fps)) or fps * 5


def plan(shot, workers):
    n = frames_of(shot); size = math.ceil(n / workers)
    return [f"{s}-{min(n, s + size - 1)}" for s in range(1, n + 1, size)]


def stitch(folder, fps):
    folder = Path(folder); out = folder / f"{folder.name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-pattern_type", "glob",
                    "-i", str(next(folder.glob("frames_final*"), folder / "frames") / "*.png"), "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["plan", "render", "stitch"]); ap.add_argument("path")
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--range"); ap.add_argument("--quality", default="final")
    ap.add_argument("--fps", type=int, default=30); a = ap.parse_args()
    if a.cmd == "stitch":
        print(stitch(a.path, a.fps)); return
    shot = json.loads(Path(a.path).read_text())
    if a.cmd == "plan":
        print(json.dumps(plan(shot, a.workers))); return
    lo, hi = map(int, a.range.split("-"))
    print(B.render(Path(a.path).resolve(), B.out_dir(a.path), a.quality, frame_range=(lo, hi), fps=a.fps))


if __name__ == "__main__":
    main()
